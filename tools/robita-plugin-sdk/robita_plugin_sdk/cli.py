"""CLI for Robita Plugin SDK: ``robita-plugin {init,validate,dev,pack,publish}``.

Validates Agent Plugins v1.0 bundles against Robita Markt Golden Rule 21 checks
using explicit, standard-library validators (no regular expressions):
  1. Valid manifest (``plugin.json``) and naming rules
  2. Remote-only HTTPS MCP transport in ``mcp.json`` (no local ``stdio``)
  3. Safe archive paths (no symlinks or directory traversal outside bundle root)
  4. Sealed HTML UI checks via ``html.parser.HTMLParser`` (no external scripts,
     no outbound network APIs, and no storage/parent frame access)
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import posixpath
import sys
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import urlsplit

from robita_plugin_sdk.templates import (
    HARDENED_MCP_DOCKERFILE,
    MCP_SERVER_TEMPLATE,
    MCP_SCHEMA_URL,
    PLUGIN_SCHEMA_URL,
    mcp_json_template,
    plugin_json_template,
    sealed_html_template,
    skill_md_template,
    vscode_launch_json,
    vscode_tasks_json,
)

# Directories and local environment files excluded when creating release ZIP bundles.
_PACK_EXCLUDE_DIRS = frozenset({
    ".git",
    ".vscode",
    "__pycache__",
    "node_modules",
    "dist",
    ".venv",
    "venv",
    "docker",
})
_PACK_EXCLUDE_FILES = frozenset({".env", ".DS_Store"})

_LOWERCASE_ALNUM = frozenset("abcdefghijklmnopqrstuvwxyz0123456789")
_PLUGIN_NAME_CHARS = _LOWERCASE_ALNUM | frozenset(".-")
_SKILL_NAME_CHARS = _LOWERCASE_ALNUM | frozenset("-")


@dataclass
class ValidationIssue:
    """Single validation problem found while inspecting a plugin directory."""

    code: str
    message: str


def is_valid_plugin_name(name: object) -> bool:
    """Return True if ``name`` is a valid Robita / Agent Plugins v1.0 slug.

    Rules:
      - Non-empty string, at most 64 characters
      - Only lowercase ASCII letters, digits, ``-``, and ``.``
      - Starts and ends with a lowercase letter or digit
      - No consecutive ``--`` or ``..`` sequences
    """
    if not isinstance(name, str) or not (1 <= len(name) <= 64):
        return False
    if "--" in name or ".." in name:
        return False
    if name[0] not in _LOWERCASE_ALNUM or name[-1] not in _LOWERCASE_ALNUM:
        return False
    return all(ch in _PLUGIN_NAME_CHARS for ch in name)


def is_valid_skill_name(name: object) -> bool:
    """Return True if ``name`` is a valid skill directory slug (lowercase + hyphens)."""
    if not isinstance(name, str) or not name:
        return False
    if "--" in name:
        return False
    if name[0] not in _LOWERCASE_ALNUM or name[-1] not in _LOWERCASE_ALNUM:
        return False
    return all(ch in _SKILL_NAME_CHARS for ch in name)


class _ExternalScriptDetector(HTMLParser):
    """HTML parser that flags any ``<script src="...">`` pointing off-bundle."""

    def __init__(self) -> None:
        super().__init__()
        self.found_external = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "script" or self.found_external:
            return
        for attr_name, attr_val in attrs:
            if attr_name.lower() == "src" and attr_val is not None:
                src = attr_val.strip().lower()
                if src.startswith(("http:", "https:", "//", "data:")):
                    self.found_external = True
                    return


def has_external_script_tag(html: str) -> bool:
    """Return True if an HTML document loads a script from an external or data URI."""
    parser = _ExternalScriptDetector()
    parser.feed(html)
    parser.close()
    return parser.found_external


def _contains_token(source: str, token: str) -> bool:
    """Return True when ``token`` appears on identifier boundaries (case-insensitive)."""
    lowered = source.lower()
    target = token.lower()
    start = 0
    while True:
        idx = lowered.find(target, start)
        if idx < 0:
            return False
        before_ok = idx == 0 or not (lowered[idx - 1].isalnum() or lowered[idx - 1] == "_")
        after = idx + len(target)
        after_ok = after >= len(lowered) or not (lowered[after].isalnum() or lowered[after] == "_")
        if before_ok and after_ok:
            return True
        start = after


def _contains_function_call(source: str, fn_name: str) -> bool:
    """Return True when ``fn_name(`` is invoked on an identifier boundary."""
    lowered = source.lower()
    target = fn_name.lower()
    start = 0
    while True:
        idx = lowered.find(target, start)
        if idx < 0:
            return False
        before_ok = idx == 0 or not (lowered[idx - 1].isalnum() or lowered[idx - 1] == "_")
        after = idx + len(target)
        if before_ok and lowered[after:].lstrip().startswith("("):
            return True
        start = after


def has_forbidden_network_api(source: str) -> bool:
    """Check sealed UI assets for outbound network APIs forbidden under ``connect-src 'none'``."""
    return (
        _contains_function_call(source, "fetch")
        or _contains_token(source, "XMLHttpRequest")
        or _contains_token(source, "WebSocket")
        or _contains_token(source, "navigator.sendBeacon")
    )


def has_sandbox_escape_api(source: str) -> bool:
    """Check sealed UI assets for parent-frame or browser storage access."""
    return any(
        _contains_token(source, api)
        for api in (
            "window.parent",
            "window.top",
            "document.cookie",
            "localStorage",
            "sessionStorage",
        )
    )


def _validate_manifest(root: Path) -> list[ValidationIssue]:
    """Validate root ``plugin.json`` existence, JSON syntax, schema URI, and slug."""
    manifest_path = root / "plugin.json"
    if not manifest_path.is_file():
        return [ValidationIssue("invalid_manifest", "Missing required root plugin.json.")]

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [ValidationIssue("invalid_manifest", f"plugin.json is not valid JSON: {exc}")]

    if not isinstance(manifest, dict):
        return [ValidationIssue("invalid_manifest", "plugin.json root value must be a JSON object.")]

    issues: list[ValidationIssue] = []
    if manifest.get("$schema") != PLUGIN_SCHEMA_URL:
        issues.append(ValidationIssue("invalid_manifest", f"$schema must be {PLUGIN_SCHEMA_URL!r}."))
    name = manifest.get("name")
    if not is_valid_plugin_name(name):
        issues.append(ValidationIssue("invalid_manifest", f"Invalid plugin name {name!r}."))
    return issues


def _validate_mcp_config(root: Path) -> list[ValidationIssue]:
    """Validate optional ``mcp.json`` — only remote HTTPS endpoints are allowed (no ``stdio``)."""
    mcp_path = root / "mcp.json"
    if not mcp_path.is_file():
        return []

    try:
        mcp = json.loads(mcp_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return [ValidationIssue("invalid_mcp_config", f"mcp.json is not valid JSON: {exc}")]

    if not isinstance(mcp, dict):
        return [ValidationIssue("invalid_mcp_config", "mcp.json root value must be a JSON object.")]

    issues: list[ValidationIssue] = []
    if mcp.get("$schema") != MCP_SCHEMA_URL:
        issues.append(ValidationIssue("invalid_mcp_config", f"mcp.json $schema must be {MCP_SCHEMA_URL!r}."))

    servers = mcp.get("mcpServers")
    if not isinstance(servers, dict):
        issues.append(ValidationIssue("invalid_mcp_config", "mcp.json must contain an mcpServers object."))
        return issues

    for srv_id, cfg in servers.items():
        if not isinstance(cfg, dict):
            issues.append(ValidationIssue("invalid_mcp_config", f"mcpServers.{srv_id} must be an object."))
            continue
        transport = cfg.get("type")
        if transport == "stdio":
            issues.append(
                ValidationIssue(
                    "stdio_not_allowed",
                    f"MCP server {srv_id!r} uses 'stdio', which is forbidden on Robita cloud. "
                    "Use remote 'streamable-http' HTTPS.",
                )
            )
        elif transport in ("streamable-http", "sse"):
            url = str(cfg.get("url") or "")
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not parsed.hostname:
                issues.append(
                    ValidationIssue(
                        "invalid_mcp_config",
                        f"MCP server {srv_id!r} URL must use https:// (got {url!r}).",
                    )
                )
        else:
            issues.append(ValidationIssue("invalid_mcp_config", f"Unsupported MCP transport {transport!r}."))

    return issues


def validate_plugin_dir(root: Path) -> list[ValidationIssue]:
    """Validate an unpacked Agent Plugins v1.0 directory against Robita Markt Rule 21 checks."""
    if not root.is_dir():
        return [ValidationIssue("missing_dir", f"Plugin directory does not exist: {root}")]

    issues: list[ValidationIssue] = []
    issues.extend(_validate_manifest(root))
    issues.extend(_validate_mcp_config(root))

    resolved_root = root.resolve()

    # Walk the bundle tree without following symlinks to guarantee safe ZIP contents.
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dp = Path(dirpath)
        dirnames[:] = [d for d in dirnames if d not in _PACK_EXCLUDE_DIRS]
        for d in list(dirnames):
            if (dp / d).is_symlink():
                issues.append(ValidationIssue("symlink_forbidden", f"Symlink directory is forbidden: {dp / d}"))
                dirnames.remove(d)

        for fname in filenames:
            if fname in _PACK_EXCLUDE_FILES:
                continue
            fpath = dp / fname
            if fpath.is_symlink():
                issues.append(ValidationIssue("symlink_forbidden", f"Symlink file is forbidden: {fpath}"))
                continue
            try:
                fpath.resolve().relative_to(resolved_root)
            except ValueError:
                issues.append(ValidationIssue("path_traversal", f"Path escapes plugin root: {fpath}"))
                continue

            rel = fpath.relative_to(root).as_posix()
            parts = rel.split("/")
            if len(parts) == 3 and parts[0] == "skills" and parts[2] == "SKILL.md":
                if not is_valid_skill_name(parts[1]):
                    issues.append(ValidationIssue("invalid_skill", f"Invalid skill directory name: {parts[1]!r}"))

            ext = fpath.suffix.lower()
            if ext in (".html", ".htm", ".js", ".mjs"):
                text = fpath.read_text(encoding="utf-8", errors="replace")
                if ext in (".html", ".htm") and has_external_script_tag(text):
                    issues.append(
                        ValidationIssue("external_script_forbidden", f"{rel} contains an external <script src=...>.")
                    )
                if has_forbidden_network_api(text):
                    issues.append(
                        ValidationIssue(
                            "network_api_forbidden",
                            f"{rel} calls a forbidden network API (fetch/XHR/WebSocket).",
                        )
                    )
                if has_sandbox_escape_api(text):
                    issues.append(
                        ValidationIssue(
                            "sandbox_escape_forbidden",
                            f"{rel} accesses parent/storage/cookies.",
                        )
                    )

    return issues


def pack_plugin_dir(root: Path, output_zip: Path) -> tuple[Path, str, int]:
    """Validate and deterministically pack a plugin directory into an Agent Plugins v1.0 ZIP.

    Uses fixed ZIP timestamps so repeated builds produce identical SHA-256 digests.
    """
    issues = validate_plugin_dir(root)
    if issues:
        summary = "; ".join(f"[{i.code}] {i.message}" for i in issues)
        raise ValueError(f"Plugin validation failed: {summary}")

    output_zip.parent.mkdir(parents=True, exist_ok=True)
    entries: list[tuple[str, bytes]] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in _PACK_EXCLUDE_DIRS)
        dp = Path(dirpath)
        for fname in sorted(filenames):
            if fname in _PACK_EXCLUDE_FILES or fname.endswith(".agent-plugin.zip"):
                continue
            fpath = dp / fname
            if fpath.is_symlink() or fpath.resolve() == output_zip.resolve():
                continue
            rel = posixpath.normpath(fpath.relative_to(root).as_posix())
            entries.append((rel, fpath.read_bytes()))

    entries.sort(key=lambda item: item[0])
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data in entries:
            zi = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(zi, data)

    raw = output_zip.read_bytes()
    return output_zip, hashlib.sha256(raw).hexdigest(), len(entries)


# ---------------------------------------------------------------------------
# Subcommands: init, validate, dev, pack, publish
# ---------------------------------------------------------------------------


def cmd_init(args: argparse.Namespace) -> int:
    """Scaffold a new Agent Plugins v1.0 directory with VS Code tasks and templates."""
    name = args.name.strip().lower()
    if not is_valid_plugin_name(name):
        print(
            f"error: invalid plugin name {name!r} (lowercase alphanumeric, hyphens, dots; max 64 chars)",
            file=sys.stderr,
        )
        return 2
    target = Path(args.dir or name)
    if target.exists() and any(target.iterdir()) and not args.force:
        print(
            f"error: target directory {target} already exists and is not empty (use --force to overwrite)",
            file=sys.stderr,
        )
        return 2

    target.mkdir(parents=True, exist_ok=True)
    (target / "plugin.json").write_text(plugin_json_template(name, template=args.template), encoding="utf-8")

    skill_dir = target / "skills" / (f"{name}-assistant" if args.template == "rtalk-bot" else f"{name}-skill")
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_md_template(name, template=args.template), encoding="utf-8")

    vscode_dir = target / ".vscode"
    vscode_dir.mkdir(parents=True, exist_ok=True)
    (vscode_dir / "tasks.json").write_text(vscode_tasks_json(name), encoding="utf-8")
    (vscode_dir / "launch.json").write_text(vscode_launch_json(name), encoding="utf-8")

    if args.template == "html-ui":
        ui_dir = target / "tech.robita" / "ui"
        ui_dir.mkdir(parents=True, exist_ok=True)
        (ui_dir / "index.html").write_text(sealed_html_template(name), encoding="utf-8")

    if args.template == "mcp-docker":
        (target / "mcp.json").write_text(mcp_json_template(name), encoding="utf-8")
        docker_dir = target / "docker"
        docker_dir.mkdir(parents=True, exist_ok=True)
        (docker_dir / "Dockerfile").write_text(HARDENED_MCP_DOCKERFILE, encoding="utf-8")
        (docker_dir / "mcp_server.py").write_text(MCP_SERVER_TEMPLATE, encoding="utf-8")

    print(f"Initialized Robita plugin {name!r} ({args.template}) in {target}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    """Validate a local plugin folder and print clear diagnostics."""
    root = Path(args.path)
    issues = validate_plugin_dir(root)
    if issues:
        for issue in issues:
            print(f"FAIL [{issue.code}]: {issue.message}", file=sys.stderr)
        return 1
    print(f"OK: {root} is a valid Agent Plugins v1.0 Robita bundle.")
    return 0


def cmd_dev(args: argparse.Namespace) -> int:
    """Validate locally and print the next command for Docker MCP or My Markt testing."""
    root = Path(args.path)
    issues = validate_plugin_dir(root)
    if issues:
        for issue in issues:
            print(f"FAIL [{issue.code}]: {issue.message}", file=sys.stderr)
        return 1
    print(f"Validated {root} cleanly.")
    docker_file = root / "docker" / "Dockerfile"
    if docker_file.is_file():
        print("Remote MCP Docker template detected. Run isolated locally with:")
        print(f"  docker build -f {docker_file} -t robita-plugin-local {docker_file.parent}")
        print(
            "  docker run --rm --read-only --cap-drop=ALL "
            "--security-opt=no-new-privileges:true -p 8787:8787 robita-plugin-local"
        )
    else:
        print("Declarative plugin ready. Pack & upload to My Markt (private visibility) for instant signed testing:")
        print(f"  robita-plugin pack {root} -o dist/plugin.agent-plugin.zip")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    """Pack a validated plugin directory into a reproducible ``.agent-plugin.zip``."""
    root = Path(args.path)
    out = Path(args.output) if args.output else root / "dist" / f"{root.resolve().name}.agent-plugin.zip"
    try:
        zip_path, digest, count = pack_plugin_dir(root, out)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Packed {count} file(s) -> {zip_path}")
    print(f"SHA-256: {digest}")
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    """Pack (if directory) and upload a plugin bundle to Robita Markt / My Markt."""
    src = Path(args.source)
    if src.is_dir():
        out = src / "dist" / f"{src.resolve().name}.agent-plugin.zip"
        try:
            zip_path, _digest, _count = pack_plugin_dir(src, out)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    elif src.is_file():
        zip_path = src
    else:
        print(f"error: source not found: {src}", file=sys.stderr)
        return 2

    server = (args.server or os.environ.get("ROBITA_SERVER_URL") or "").rstrip("/")
    token = args.token or os.environ.get("ROBITA_API_TOKEN") or ""
    if not server or not token:
        print("error: --server (or ROBITA_SERVER_URL) and --token (or ROBITA_API_TOKEN) are required.", file=sys.stderr)
        return 2

    payload = json.dumps({
        "zipBase64": base64.b64encode(zip_path.read_bytes()).decode("ascii"),
        "visibility": args.visibility,
        "notes": args.notes or "",
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{server}/api/v1/me/markt/submissions",
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            sub = data.get("submission") or {}
            print(f"Published {sub.get('appId')} (visibility={sub.get('visibility')}, state={sub.get('state')})")
            return 0
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"Publish rejected (HTTP {exc.code}): {body}", file=sys.stderr)
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"Publish failed: {exc}", file=sys.stderr)
        return 1


def build_parser() -> argparse.ArgumentParser:
    """Create the top-level ``robita-plugin`` argument parser."""
    parser = argparse.ArgumentParser(prog="robita-plugin", description="Robita Plugin SDK CLI (Agent Plugins v1.0)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new Agent Plugins v1.0 plugin with VS Code config")
    p_init.add_argument("name", help="Plugin slug (lowercase alphanumeric + hyphens)")
    p_init.add_argument("--template", choices=["declarative", "rtalk-bot", "mcp-docker", "html-ui"], default="declarative")
    p_init.add_argument("--dir", help="Target directory (defaults to ./<name>)")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_val = sub.add_parser("validate", help="Validate plugin manifest, skills, paths, and HTML sandbox rules")
    p_val.add_argument("path", nargs="?", default=".")
    p_val.set_defaults(func=cmd_validate)

    p_dev = sub.add_parser("dev", help="Validate and show local dev / isolated Docker MCP run steps")
    p_dev.add_argument("path", nargs="?", default=".")
    p_dev.set_defaults(func=cmd_dev)

    p_pack = sub.add_parser("pack", help="Validate and pack a deterministic .agent-plugin.zip bundle")
    p_pack.add_argument("path", nargs="?", default=".")
    p_pack.add_argument("-o", "--output", help="Output ZIP path")
    p_pack.set_defaults(func=cmd_pack)

    p_pub = sub.add_parser("publish", help="Upload a plugin directory or ZIP to Robita My Markt")
    p_pub.add_argument("source", nargs="?", default=".")
    p_pub.add_argument("--server", help="Robita Core base URL (e.g. https://chat.robita.tech)")
    p_pub.add_argument("--token", help="Robita Bearer token or API key")
    p_pub.add_argument("--visibility", choices=["private", "org", "public-lab"], default="private")
    p_pub.add_argument("--notes", default="")
    p_pub.set_defaults(func=cmd_publish)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning POSIX exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
