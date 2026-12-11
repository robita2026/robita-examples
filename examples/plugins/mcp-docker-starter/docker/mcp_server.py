"""Minimal hardened streamable-http MCP server template (Rule 21).

Run on your own host or isolated container:
  docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges:true \
    -p 8787:8787 <image>
"""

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
