"""Runnable Robita MCP Streamable HTTP Client (Python).

Connects an external agent or script to a Robita account using a Personal API Key
(`pat_...`) or OAuth 2.1 access token over Streamable HTTP JSON-RPC (`POST /api/v1/mcp`).

Usage:
    export ROBITA_API_KEY="pat_..."
    python robita_mcp_client.py
    python robita_mcp_client.py --call robita_whoami
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import httpx

DEFAULT_URL = "https://chat.robita.tech/api/v1/mcp"
PROTOCOL_VERSION = "2025-11-25"


class RobitaMcpClient:
    """Minimal stateless Streamable HTTP MCP client for Robita."""

    def __init__(self, *, url: str, api_key: str, timeout: float = 30.0) -> None:
        self.url = url.rstrip("/")
        self.api_key = api_key
        self.protocol_version = PROTOCOL_VERSION
        self._id = 0
        self._client = httpx.Client(timeout=timeout)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> RobitaMcpClient:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _rpc(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        include_version_header: bool = True,
    ) -> dict[str, Any]:
        self._id += 1
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if include_version_header:
            headers["MCP-Protocol-Version"] = self.protocol_version

        payload: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._id,
            "method": method,
            "params": params or {},
        }
        response = self._client.post(self.url, headers=headers, json=payload)
        response.raise_for_status()
        body = response.json()
        if "error" in body and body["error"] is not None:
            raise RuntimeError(f"MCP error {body['error']}")
        return body.get("result", {})

    def initialize(self) -> dict[str, Any]:
        result = self._rpc(
            "initialize",
            {
                "protocolVersion": self.protocol_version,
                "capabilities": {},
                "clientInfo": {"name": "robita-examples-python", "version": "1.0.0"},
            },
            include_version_header=False,
        )
        if isinstance(result.get("protocolVersion"), str):
            self.protocol_version = result["protocolVersion"]
        return result

    def list_tools(self) -> list[dict[str, Any]]:
        return list(self._rpc("tools/list").get("tools", []))

    def list_resources(self) -> list[dict[str, Any]]:
        return list(self._rpc("resources/list").get("resources", []))

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._rpc("tools/call", {"name": name, "arguments": arguments or {}})


def main() -> int:
    parser = argparse.ArgumentParser(description="Connect to Robita via MCP Streamable HTTP")
    parser.add_argument("--url", default=os.environ.get("ROBITA_MCP_URL", DEFAULT_URL))
    parser.add_argument("--api-key", default=os.environ.get("ROBITA_API_KEY", ""))
    parser.add_argument("--call", help="Optional tool name to invoke (e.g. robita_whoami)")
    parser.add_argument("--args", default="{}", help="JSON object of tool arguments")
    args = parser.parse_args()

    if not args.api_key:
        print("Error: set ROBITA_API_KEY or pass --api-key", file=sys.stderr)
        return 1

    with RobitaMcpClient(url=args.url, api_key=args.api_key) as client:
        init = client.initialize()
        print("Connected to Robita MCP:", json.dumps(init.get("serverInfo", {}), indent=2))
        print(f"Negotiated protocolVersion: {client.protocol_version}")

        tools = client.list_tools()
        print(f"\nAvailable tools ({len(tools)}):")
        for tool in tools:
            print(f"  - {tool.get('name')}: {tool.get('title') or tool.get('description', '')[:80]}")

        if args.call:
            tool_args = json.loads(args.args)
            print(f"\nCalling {args.call}({tool_args})...")
            res = client.call_tool(args.call, tool_args)
            print(json.dumps(res, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
