"""Templates for ``robita-plugin init`` (Agent Plugins v1.0 + VS Code + Hardened Docker MCP)."""

from __future__ import annotations

import json
from typing import Any

PLUGIN_SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA_URL = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"

SEALED_HTML_CSP = (
    "default-src 'none'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self' data:; "
    "connect-src 'none'; "
    "frame-ancestors 'self'; "
    "base-uri 'none'; "
    "form-action 'none'"
)


def plugin_json_template(name: str, *, template: str = "declarative", title: str | None = None) -> str:
    display = title or " ".join(part.capitalize() for part in name.split("-"))
    reads = ["project:rag"]
    writes: list[str] = ["talk:channel:reply"] if template == "rtalk-bot" else []
    ext: dict[str, Any] = {
        "title": display,
        "category": "support" if template == "rtalk-bot" else "productivity",
        "text": {
            "en": {
                "tagline": f"{display} plugin for Robita Markt.",
                "description": f"Custom Agent Plugins v1.0 bundle for {display}.",
            },
            "de": {
                "tagline": f"{display}-Plugin für Robita Markt.",
                "description": f"Eigenes Agent-Plugins-v1.0-Paket für {display}.",
            },
            "fr": {
                "tagline": f"Plugin {display} pour Robita Markt.",
                "description": f"Paquet Agent Plugins v1.0 personnalisé pour {display}.",
            },
            "ar": {
                "tagline": f"إضافة {display} لسوق Robita Markt.",
                "description": f"حزمة Agent Plugins v1.0 مخصّصة لـ {display}.",
            },
        },
        "permissions": {
            "reads": reads,
            "writes": writes,
            "externalHosts": [],
            "approvalRequired": False,
        },
    }
    if template == "rtalk-bot":
        ext["rtalkBot"] = {
            "enabled": True,
            "trigger": "channel_message",
            "ignoreBots": True,
            "scopes": ["talk:channel:read", "talk:channel:reply"],
            "bindProjectRag": True,
            "maxRepliesPerMinute": 10,
            "maxCreditsPerDay": 5000,
        }
    manifest = {
        "$schema": PLUGIN_SCHEMA_URL,
        "name": name,
        "version": "1.0.0",
        "description": f"{display} custom plugin for Robita.",
        "author": {"name": "Your Name"},
        "license": "MIT",
        "keywords": [name, "robita", template],
        "extensions": {"tech.robita": ext},
    }
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def skill_md_template(name: str, *, template: str = "declarative") -> str:
    if template == "rtalk-bot":
        return (
            "---\n"
            f"name: {name}-assistant\n"
            f'description: "RTalk channel assistant for {name} grounded in bound Project documents"\n'
            'when-to-use: "When a customer or colleague asks a question in the bound RTalk channel"\n'
            "allowed-tools:\n"
            "  - search_kb\n"
            "---\n"
            "You are a scoped RTalk channel assistant.\n"
            "1. Search the bound Project's knowledge base (`search_kb`) before answering.\n"
            "2. Cite the exact document name and section for every factual claim.\n"
            "3. If the answer is NOT in the bound Project documentation, never guess: state plainly\n"
            "   that the information is not documented and escalate to a human specialist.\n"
        )
    return (
        "---\n"
        f"name: {name}-skill\n"
        f'description: "Core skill for {name}"\n'
        f'when-to-use: "When the user asks for help with {name}"\n'
        "allowed-tools:\n"
        "  - search_kb\n"
        "---\n"
        f"Follow the instructions for {name}. Always cite sources from the user's bound project.\n"
    )


def mcp_json_template(name: str, url: str = "https://mcp.example.com/mcp") -> str:
    return (
        json.dumps(
            {
                "$schema": MCP_SCHEMA_URL,
                "mcpServers": {
                    name: {
                        "type": "streamable-http",
                        "url": url,
                        "headers": {"Accept": "application/json"},
                    }
                },
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n"
    )


def sealed_html_template(name: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta http-equiv="Content-Security-Policy" content="{SEALED_HTML_CSP}" />
  <title>{name}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 1.5rem; color: #111827; background: #ffffff; }}
    .card {{ border: 1px solid #e5e7eb; border-radius: 12px; padding: 1rem 1.25rem; max-width: 40rem; }}
  </style>
</head>
<body>
  <main class="card">
    <h1>{name}</h1>
    <p>Sealed Robita Markt HTML UI (<code>connect-src 'none'</code>).</p>
  </main>
</body>
</html>
"""


def vscode_tasks_json(name: str) -> str:
    return (
        json.dumps(
            {
                "version": "2.0.0",
                "tasks": [
                    {
                        "label": "Robita Plugin: Validate",
                        "type": "shell",
                        "command": "robita-plugin validate .",
                        "group": {"kind": "test", "isDefault": True},
                        "problemMatcher": [],
                    },
                    {
                        "label": "Robita Plugin: Pack ZIP",
                        "type": "shell",
                        "command": f"robita-plugin pack . -o dist/{name}.agent-plugin.zip",
                        "group": {"kind": "build", "isDefault": True},
                        "problemMatcher": [],
                    },
                    {
                        "label": "Robita Plugin: Build Hardened MCP Docker Image",
                        "type": "shell",
                        "command": f"docker build -f docker/Dockerfile -t {name}-mcp:local docker/",
                        "problemMatcher": [],
                    },
                    {
                        "label": "Robita Plugin: Publish to My Markt (Private)",
                        "type": "shell",
                        "command": "robita-plugin publish . --server ${env:ROBITA_SERVER_URL} --token ${env:ROBITA_API_TOKEN} --visibility private",
                        "problemMatcher": [],
                    },
                ],
            },
            indent=2,
        )
        + "\n"
    )


def vscode_launch_json(name: str) -> str:
    return (
        json.dumps(
            {
                "version": "0.2.0",
                "configurations": [
                    {
                        "name": f"Debug {name} MCP Server",
                        "type": "debugpy",
                        "request": "launch",
                        "program": "${workspaceFolder}/docker/mcp_server.py",
                        "console": "integratedTerminal",
                        "env": {"PORT": "8787", "HOST": "127.0.0.1"},
                    },
                    {
                        "name": "Validate Plugin Bundle",
                        "type": "debugpy",
                        "request": "launch",
                        "module": "robita_plugin_sdk.cli",
                        "args": ["validate", "${workspaceFolder}"],
                        "console": "integratedTerminal",
                    },
                ],
            },
            indent=2,
        )
        + "\n"
    )


HARDENED_MCP_DOCKERFILE = """# Hardened non-root Docker template for Remote MCP / A2A Custom Code Plugins (Rule 21)
# Deploy on YOUR OWN host or an isolated Plugin Runner — NEVER inside robita-core or robita-net.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    PIP_NO_CACHE_DIR=1 \\
    PIP_DISABLE_PIP_VERSION_CHECK=1 \\
    PORT=8787

RUN groupadd --gid 10001 plugin && \\
    useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin plugin

WORKDIR /app
COPY --chown=10001:10001 mcp_server.py /app/mcp_server.py

# Drop root privileges permanently
USER 10001:10001

EXPOSE 8787

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \\
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8787/health', timeout=3)" || exit 1

CMD ["python", "/app/mcp_server.py"]
"""


MCP_SERVER_TEMPLATE = """\"\"\"Minimal hardened streamable-http MCP server template (Rule 21).

Run on your own host or isolated container:
  docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges:true \\
    -p 8787:8787 <image>
\"\"\"

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


class McpHandler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/health":
            self._send(200, {"status": "ok"})
            return
        self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads(self.rfile.read(length) or b"{}")
        method = body.get("method")
        req_id = body.get("id")
        if method == "initialize":
            self._send(200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2025-03-26",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "custom-mcp-plugin", "version": "1.0.0"},
                },
            })
            return
        if method == "tools/list":
            self._send(200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "ping",
                            "description": "Verify remote MCP connectivity",
                            "inputSchema": {"type": "object", "properties": {}},
                        }
                    ]
                },
            })
            return
        if method == "tools/call":
            self._send(200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": "pong"}]},
            })
            return
        self._send(400, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}})


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8787"))
    HTTPServer((host, port), McpHandler).serve_forever()
"""
