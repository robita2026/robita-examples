"""A small MCP tool server. Python standard library only.

Put it behind https and write that address into ../mcp.json. If it holds real data,
check an Authorization header here: each person enters their own key after the install.
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer


STOCK = {"P-100": 14, "P-220": 0, "P-310": 63}


def stock_level(article: str) -> str:
    """Your business logic. The sample reads made-up numbers."""
    return f"{article}: {STOCK[article]} pieces" if article in STOCK else f"I do not know the article {article}."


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
                    "serverInfo": {"name": "stock-levels", "version": "1.0.0"},
                },
            })
            return
        if req_id is None:  # a notification gets no answer
            self.send_response(202)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if method == "tools/list":
            self._send(200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "stock_level",
                            "description": "Says how many pieces of an article are in stock",
                            "inputSchema": {
                                "type": "object",
                                "properties": {"article": {"type": "string", "description": "Article number, for example P-100"}},
                                "required": ["article"],
                            },
                            "annotations": {"readOnlyHint": True},
                        }
                    ]
                },
            })
            return
        if method == "tools/call":
            params = body.get("params") or {}
            if params.get("name") != "stock_level":
                self._send(200, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": "Unknown tool"}})
                return
            text = stock_level(str((params.get("arguments") or {}).get("article", "")))
            self._send(200, {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": text}]},
            })
            return
        self._send(400, {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}})


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8787"))
    HTTPServer((host, port), McpHandler).serve_forever()
