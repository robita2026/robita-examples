"""Minimal hardened Streamable HTTP MCP server starter (Golden Rule 21).

=============================================================================
HOW TO RUN & TEST LOCALLY
=============================================================================
1. Run with Python directly during development:
     python mcp_server.py
2. Or build & run in an isolated non-root container:
     docker build -t my-mcp-plugin:1.0.0 .
     docker run --rm --read-only --cap-drop=ALL \\
       --security-opt=no-new-privileges:true --pids-limit=64 --memory=256m \\
       -p 8787:8787 my-mcp-plugin:1.0.0
3. Test locally with curl:
     curl -s http://127.0.0.1:8787/health
     curl -s -X POST http://127.0.0.1:8787/ \\
       -H "Content-Type: application/json" \\
       -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"ping","arguments":{}}}'

Add your own tools to `TOOLS` and dispatch logic in `call_tool(name, arguments)`.
=============================================================================
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any

# Declare each MCP tool exposed by this container here.
TOOLS: list[dict[str, Any]] = [
    {
        "name": "ping",
        "description": "Verify remote MCP connectivity",
        "inputSchema": {"type": "object", "properties": {}},
    }
]


def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute a tool call requested by Robita.

    --- ADD YOUR CUSTOM TOOL HANDLERS HERE ---
    """
    if name == "ping":
        return {"content": [{"type": "text", "text": "pong"}]}
    return {
        "isError": True,
        "content": [{"type": "text", "text": f"Unknown tool: {name}"}],
    }


class McpHandler(BaseHTTPRequestHandler):
    """Minimal stateless HTTP JSON-RPC handler for MCP `initialize`, `tools/list`, `tools/call`."""

    def _send(self, code: int, payload: dict[str, Any]) -> None:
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
        params = body.get("params") or {}

        if method == "initialize":
            self._send(
                200,
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2025-11-25",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "custom-mcp-plugin", "version": "1.0.0"},
                    },
                },
            )
            return

        if method == "tools/list":
            self._send(200, {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
            return

        if method == "tools/call":
            tool_name = str(params.get("name") or "")
            tool_args = params.get("arguments") or {}
            self._send(200, {"jsonrpc": "2.0", "id": req_id, "result": call_tool(tool_name, tool_args)})
            return

        self._send(
            400,
            {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}},
        )


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8787"))
    print(f"Custom MCP starter listening on http://{host}:{port}")
    HTTPServer((host, port), McpHandler).serve_forever()
