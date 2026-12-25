"""A small client for Robita's MCP server.

    export ROBITA_API_KEY="rbk_..."
    python robita_mcp_client.py                                   which tools may this key use?
    python robita_mcp_client.py robita_whoami                     call one tool
    python robita_mcp_client.py drive_search '{"query": "offer"}'  call a tool with arguments
"""

from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

import httpx

URL = "https://chat.robita.tech/api/v1/mcp"
VERSION = "2026-07-28"


class RobitaMcp:
    def __init__(self, key: str, url: str = URL) -> None:
        self.url, self.count = url, 0
        self.http = httpx.Client(timeout=120, headers={
            "Authorization": f"Bearer {key}", "MCP-Protocol-Version": VERSION,
            "Accept": "application/json, text/event-stream"})

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """One request. There is no session and no handshake: each request stands alone."""
        self.count += 1
        params = {**(params or {}), "_meta": {
            "io.modelcontextprotocol/protocolVersion": VERSION,
            "io.modelcontextprotocol/clientCapabilities": {}}}
        headers = {"Mcp-Method": method}
        if method == "tools/call":
            headers["Mcp-Name"] = params["name"]
        payload = {"jsonrpc": "2.0", "id": self.count, "method": method, "params": params}
        for attempt in range(6):
            response = self.http.post(self.url, headers=headers, json=payload)
            if response.status_code != 429:  # 429: too many calls at once, nothing was done
                break
            wait = response.headers.get("Retry-After", "")
            time.sleep(min(int(wait) if wait.isdigit() else 2 ** attempt, 30))
        if response.status_code == 401:
            raise RuntimeError("The key is wrong, expired or revoked. Make a new one in Robita.")
        try:
            body = response.json()
        except ValueError:
            raise RuntimeError(f"HTTP {response.status_code}: {response.text[:300]}") from None
        if "result" not in body:
            raise RuntimeError(f"HTTP {response.status_code}: {body.get('error') or body}")
        return body["result"]

    def tools(self) -> list[dict[str, Any]]:
        tools, cursor = [], None
        while True:
            page = self.request("tools/list", {"cursor": cursor} if cursor else {})
            tools += page["tools"]
            cursor = page.get("nextCursor")
            if not cursor:
                return tools

    def call(self, name: str, /, **arguments: Any) -> dict[str, Any]:
        """Call a tool. A tool that could not do its work raises an error with its own words."""
        result = self.request("tools/call", {"name": name, "arguments": arguments})
        if result.get("isError"):
            raise RuntimeError(text_of(result) or "The tool failed.")
        return result


def text_of(result: dict[str, Any]) -> str:
    return "\n".join(part["text"] for part in result.get("content", []) if part.get("type") == "text")


def connect() -> RobitaMcp:
    key = os.environ.get("ROBITA_API_KEY", "")
    if not key:
        raise RuntimeError("Set ROBITA_API_KEY first. See docs/MCP_TUTORIAL.md.")
    return RobitaMcp(key, os.environ.get("ROBITA_MCP_URL", URL))


def main() -> int:
    try:
        robita = connect()
        if len(sys.argv) == 1:
            for tool in robita.tools():
                print(f"{tool['name']:32} {tool.get('title') or ''}")
        else:
            result = robita.call(sys.argv[1], **json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}"))
            print(json.dumps(result.get("structuredContent") or text_of(result), indent=2, ensure_ascii=False))
    except (httpx.HTTPError, RuntimeError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
