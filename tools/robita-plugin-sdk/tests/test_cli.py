"""Tests for tools/robita-plugin-sdk (T5.2 VS Code Developer Kit)."""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

from robita_plugin_sdk.cli import main, pack_plugin_dir, validate_plugin_dir


def test_init_validate_and_pack_declarative(tmp_path: Path):
    plugin_dir = tmp_path / "acme-support"
    rc = main(["init", "acme-support", "--dir", str(plugin_dir)])
    assert rc == 0
    assert (plugin_dir / "plugin.json").is_file()
    assert (plugin_dir / "skills" / "acme-support-skill" / "SKILL.md").is_file()
    assert (plugin_dir / ".vscode" / "tasks.json").is_file()
    assert (plugin_dir / ".vscode" / "launch.json").is_file()

    # Validate passes cleanly
    assert main(["validate", str(plugin_dir)]) == 0

    # Pack produces deterministic ZIP without .vscode/
    out_zip = tmp_path / "out.agent-plugin.zip"
    assert main(["pack", str(plugin_dir), "-o", str(out_zip)]) == 0
    assert out_zip.is_file()
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
        assert "plugin.json" in names
        assert "skills/acme-support-skill/SKILL.md" in names
        assert not any(n.startswith(".vscode/") for n in names)


def test_init_mcp_docker_creates_hardened_non_root_dockerfile(tmp_path: Path):
    plugin_dir = tmp_path / "my-mcp"
    assert main(["init", "my-mcp", "--template", "mcp-docker", "--dir", str(plugin_dir)]) == 0
    dockerfile = (plugin_dir / "docker" / "Dockerfile").read_text(encoding="utf-8")
    assert "USER 10001:10001" in dockerfile
    assert "HEALTHCHECK" in dockerfile
    assert main(["validate", str(plugin_dir)]) == 0
    assert main(["dev", str(plugin_dir)]) == 0


def test_validate_rejects_external_script_and_stdio_mcp(tmp_path: Path):
    plugin_dir = tmp_path / "bad-ui"
    assert main(["init", "bad-ui", "--dir", str(plugin_dir)]) == 0
    (plugin_dir / "tech.robita" / "ui").mkdir(parents=True)
    (plugin_dir / "tech.robita" / "ui" / "index.html").write_text(
        '<html><body><script src="https://evil.example/x.js"></script></body></html>',
        encoding="utf-8",
    )
    issues = validate_plugin_dir(plugin_dir)
    assert any(i.code == "external_script_forbidden" for i in issues)
    assert main(["validate", str(plugin_dir)]) == 1

    # A local stdio server is named as skipped; Robita never starts it
    (plugin_dir / "mcp.json").write_text(
        json.dumps({
            "$schema": "https://agent-plugins.org/schemas/1.1.0/mcp.schema.json",
            "mcpServers": {"local": {"type": "stdio", "command": "/bin/sh"}},
        }),
        encoding="utf-8",
    )
    issues2 = validate_plugin_dir(plugin_dir)
    assert any(i.code == "unsupported_transport" and i.note for i in issues2)
