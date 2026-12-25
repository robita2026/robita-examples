"""CLI for Robita Plugin SDK: ``robita-plugin {init,validate,dev,pack,publish}``."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import posixpath
import re
import sys
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence
from urllib.parse import urlsplit

from robita_plugin_sdk.templates import (
    HARDENED_MCP_DOCKERFILE,
    HOOK_TEMPLATE,
    HOOKS_SCHEMA_URL,
    MCP_SCHEMA_URL,
    MCP_SERVER_TEMPLATE,
    PLUGIN_SCHEMA_URL,
    hooks_json_template,
    mcp_json_template,
    plugin_json_template,
    skill_md_template,
    vscode_launch_json,
    vscode_tasks_json,
)

_NAME_RE = re.compile(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")
_SKILL_NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
_EXTERNAL_SCRIPT_RE = re.compile(r"<script\b[^>]*\bsrc\s*=\s*['\"]?\s*(?:https?:|//|data:)", re.IGNORECASE)
_NETWORK_API_RE = re.compile(r"\b(?:fetch\s*\(|XMLHttpRequest\b|new\s+WebSocket\b|navigator\.sendBeacon\b)", re.IGNORECASE)
_SANDBOX_ESCAPE_RE = re.compile(r"\b(?:window\.parent\b|window\.top\b|document\.cookie\b|localStorage\b|sessionStorage\b)", re.IGNORECASE)

_HOOK_EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop")

_PACK_EXCLUDE_DIRS = frozenset({".git", ".vscode", "__pycache__", "node_modules", "dist", ".venv", "venv", "docker"})
_PACK_EXCLUDE_FILES = frozenset({".env", ".DS_Store"})


@dataclass
class ValidationIssue:
    code: str
    message: str
    #: A note names a part Robita skips; the plugin still packs and loads.
    note: bool = False


def _hook_issues(root: Path) -> list[ValidationIssue]:
    path = root / "hooks.json"
    if not path.is_file():
        return []
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [ValidationIssue("invalid_hooks_config", f"hooks.json is not valid JSON: {exc}")]
    if not isinstance(config, dict) or set(config) != {"$schema", "hooks"} or not isinstance(config["hooks"], dict):
        return [ValidationIssue("invalid_hooks_config", "hooks.json needs exactly '$schema' and an object 'hooks'.")]
    issues = []
    if config["$schema"] != HOOKS_SCHEMA_URL:
        issues.append(ValidationIssue("invalid_hooks_config", f"hooks.json $schema must be {HOOKS_SCHEMA_URL!r}."))
    for event, handlers in config["hooks"].items():
        if event not in _HOOK_EVENTS or not isinstance(handlers, list) or not handlers:
            issues.append(ValidationIssue("invalid_hook", f"{event!r}: use one of {', '.join(_HOOK_EVENTS)} with a list."))
            continue
        for handler in handlers:
            command = handler.get("command") if isinstance(handler, dict) else None
            if not isinstance(command, str) or not command or set(handler) - {"command", "args", "extensions"}:
                issues.append(ValidationIssue("invalid_hook", f"{event}: a handler has 'command', 'args', 'extensions' only."))
            elif "/" in command and not (command.startswith("./") and (root / command).is_file()):
                issues.append(ValidationIssue("invalid_hook", f"{event}: {command!r} must be a file of the plugin as './path'."))
    return issues


def validate_plugin_dir(root: Path) -> list[ValidationIssue]:
    """Validate an unpacked Agent Plugins 1.1.0 directory against the checks of the Robita Markt."""
    issues: list[ValidationIssue] = []
    if not root.is_dir():
        return [ValidationIssue("missing_dir", f"Plugin directory does not exist: {root}")]

    resolved_root = root.resolve()
    manifest_path = root / "plugin.json"
    if not manifest_path.is_file():
        issues.append(ValidationIssue("invalid_manifest", "Missing required root plugin.json."))
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            issues.append(ValidationIssue("invalid_manifest", f"plugin.json is not valid JSON: {exc}"))
            manifest = None
        if isinstance(manifest, dict):
            if manifest.get("$schema") != PLUGIN_SCHEMA_URL:
                issues.append(ValidationIssue("invalid_manifest", f"$schema must be {PLUGIN_SCHEMA_URL!r}."))
            name = manifest.get("name")
            if not isinstance(name, str) or not _NAME_RE.match(name) or len(name) > 64:
                issues.append(ValidationIssue("invalid_manifest", f"Invalid plugin name {name!r}."))

    # Check mcp.json if present
    mcp_path = root / "mcp.json"
    if mcp_path.is_file():
        try:
            mcp = json.loads(mcp_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            issues.append(ValidationIssue("invalid_mcp_config", f"mcp.json is not valid JSON: {exc}"))
            mcp = None
        if isinstance(mcp, dict):
            if mcp.get("$schema") != MCP_SCHEMA_URL:
                issues.append(ValidationIssue("invalid_mcp_config", f"mcp.json $schema must be {MCP_SCHEMA_URL!r}."))
            servers = mcp.get("mcpServers")
            if not isinstance(servers, dict):
                issues.append(ValidationIssue("invalid_mcp_config", "mcp.json must contain an mcpServers object."))
            else:
                for srv_id, cfg in servers.items():
                    if not isinstance(cfg, dict):
                        issues.append(ValidationIssue("invalid_mcp_config", f"mcpServers.{srv_id} must be an object."))
                        continue
                    if cfg.get("type") in ("stdio", "sse"):
                        issues.append(
                            ValidationIssue(
                                "unsupported_transport",
                                f"MCP server {srv_id!r} uses {cfg['type']!r}; Robita skips it and connects to 'streamable-http' only.",
                                note=True,
                            )
                        )
                    elif cfg.get("type") == "streamable-http":
                        url = str(cfg.get("url") or "")
                        parsed = urlsplit(url)
                        if parsed.scheme != "https" or not parsed.hostname:
                            issues.append(ValidationIssue("invalid_mcp_config", f"MCP server {srv_id!r} URL must use https:// (got {url!r})."))
                    else:
                        issues.append(ValidationIssue("invalid_mcp_config", f"Unsupported MCP transport {cfg.get('type')!r}."))

    issues += _hook_issues(root)

    # Walk files checking symlinks, path safety, SKILL.md, and sealed HTML UI
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dp = Path(dirpath)
        # Skip non-bundle dev directories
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
                if not _SKILL_NAME_RE.match(parts[1]):
                    issues.append(ValidationIssue("invalid_skill", f"Invalid skill directory name: {parts[1]!r}"))
            ext = fpath.suffix.lower()
            if ext in (".html", ".htm", ".js", ".mjs"):
                text = fpath.read_text(encoding="utf-8", errors="replace")
                if ext in (".html", ".htm") and _EXTERNAL_SCRIPT_RE.search(text):
                    issues.append(ValidationIssue("external_script_forbidden", f"{rel} contains an external <script src=...>."))
                if _NETWORK_API_RE.search(text):
                    issues.append(ValidationIssue("network_api_forbidden", f"{rel} calls a forbidden network API (fetch/XHR/WebSocket)."))
                if _SANDBOX_ESCAPE_RE.search(text):
                    issues.append(ValidationIssue("sandbox_escape_forbidden", f"{rel} accesses parent/storage/cookies."))

    return issues


def pack_plugin_dir(root: Path, output_zip: Path) -> tuple[Path, str, int]:
    """Validate and deterministically pack a plugin directory into an Agent Plugins 1.1.0 ZIP."""
    issues = [i for i in validate_plugin_dir(root) if not i.note]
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


def cmd_init(args: argparse.Namespace) -> int:
    name = args.name.strip().lower()
    if not _NAME_RE.match(name) or len(name) > 64:
        print(f"error: invalid plugin name {name!r} (lowercase alphanumeric, hyphens, dots; max 64 chars)", file=sys.stderr)
        return 2
    target = Path(args.dir or name)
    if target.exists() and any(target.iterdir()) and not args.force:
        print(f"error: target directory {target} already exists and is not empty (use --force to overwrite)", file=sys.stderr)
        return 2

    target.mkdir(parents=True, exist_ok=True)
    (target / "plugin.json").write_text(plugin_json_template(name, template=args.template), encoding="utf-8")

    skill_dir = target / "skills" / f"{name}-skill"
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(skill_md_template(name), encoding="utf-8")

    vscode_dir = target / ".vscode"
    vscode_dir.mkdir(parents=True, exist_ok=True)
    (vscode_dir / "tasks.json").write_text(vscode_tasks_json(name), encoding="utf-8")
    (vscode_dir / "launch.json").write_text(vscode_launch_json(name), encoding="utf-8")

    if args.template == "hooks":
        (target / "hooks.json").write_text(hooks_json_template(), encoding="utf-8")
        (target / "hooks").mkdir(exist_ok=True)
        (target / "hooks" / "check_tool.py").write_text(HOOK_TEMPLATE, encoding="utf-8")

    if args.template == "mcp-docker":
        (target / "mcp.json").write_text(mcp_json_template(name), encoding="utf-8")
        docker_dir = target / "docker"
        docker_dir.mkdir(parents=True, exist_ok=True)
        (docker_dir / "Dockerfile").write_text(HARDENED_MCP_DOCKERFILE, encoding="utf-8")
        (docker_dir / "mcp_server.py").write_text(MCP_SERVER_TEMPLATE, encoding="utf-8")

    print(f"Initialized Robita plugin {name!r} ({args.template}) in {target}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    root = Path(args.path)
    issues = validate_plugin_dir(root)
    for issue in issues:
        print(f"{'NOTE' if issue.note else 'FAIL'} [{issue.code}]: {issue.message}", file=sys.stderr)
    if any(not issue.note for issue in issues):
        return 1
    print(f"OK: {root} is a valid Agent Plugins 1.1.0 Robita bundle.")
    return 0


def cmd_dev(args: argparse.Namespace) -> int:
    root = Path(args.path)
    issues = validate_plugin_dir(root)
    for issue in issues:
        print(f"{'NOTE' if issue.note else 'FAIL'} [{issue.code}]: {issue.message}", file=sys.stderr)
    if any(not issue.note for issue in issues):
        return 1
    print(f"Validated {root} cleanly.")
    docker_file = root / "docker" / "Dockerfile"
    if docker_file.is_file():
        print("Remote MCP Docker template detected. Run isolated locally with:")
        print(f"  docker build -f {docker_file} -t robita-plugin-local {docker_file.parent}")
        print("  docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges:true -p 8787:8787 robita-plugin-local")
    else:
        print("Declarative plugin ready. Pack & upload to My Markt (private visibility) for instant signed testing:")
        print(f"  robita-plugin pack {root} -o dist/plugin.agent-plugin.zip")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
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
    parser = argparse.ArgumentParser(prog="robita-plugin", description="Robita Plugin SDK CLI (Agent Plugins 1.1.0)")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new Agent Plugins 1.1.0 plugin with VS Code config")
    p_init.add_argument("name", help="Plugin slug (lowercase alphanumeric + hyphens)")
    p_init.add_argument("--template", choices=["declarative", "mcp-docker", "hooks"], default="declarative")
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
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
