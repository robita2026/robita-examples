"""Runnable Robita MCP Streamable HTTP Client (Python).

=============================================================================
QUICK START & TIPS
=============================================================================
1. Create a Personal API Key in Robita:
   https://chat.robita.tech -> Settings -> API Keys & Connected Agents
   Tip: Start with read-only scopes (e.g. `mcp:self`, `mcp:ask`) and optionally
        lock the key to a single Project or Workspace.
2. Install dependency once:
   pip install -r requirements.txt
3. Run:
   export ROBITA_API_KEY="pat_your_key_here"
   python robita_mcp_client.py                      # handshake + list tools
   python robita_mcp_client.py --call robita_whoami # inspect key scopes/limits
   python robita_mcp_client.py --call robita_chat --args '{"message":"Hi Robita"}'
=============================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

import httpx

DEFAULT_MCP_URL = "https://chat.robita.tech/api/v1/mcp"
DEFAULT_PROTOCOL_VERSION = "2025-11-25"


class RobitaMcpClient:
    """Stateless Streamable HTTP MCP client for Robita (`POST /api/v1/mcp`).

    Note: Robita does not use `Mcp-Session-Id` headers; each JSON-RPC POST
    carries your Bearer token and (after `initialize`) `MCP-Protocol-Version`.
    """

    def __init__(self, *, url: str, api_key: str, timeout: float = 30.0) -> None:
        self.url = url.rstrip("/")
        self.api_key = api_key
        self.protocol_version = DEFAULT_PROTOCOL_VERSION
        self._next_request_id = 0
        self._http = httpx.Client(timeout=timeout)

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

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
        """Send one JSON-RPC 2.0 request to Robita's MCP endpoint."""
        self._next_request_id += 1

        # All requests require Bearer authentication (Personal API Key or OAuth 2.1 token).
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        # Requests after `initialize` MUST pass the negotiated MCP-Protocol-Version header.
        if include_version_header:
            headers["MCP-Protocol-Version"] = self.protocol_version

        payload: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self._next_request_id,
            "method": method,
            "params": params or {},
        }

        response = self._http.post(self.url, headers=headers, json=payload)

        # Provide friendly hints for the most common HTTP configuration mistakes.
        if response.status_code == 401:
            raise RuntimeError(
                "401 Unauthorized: Check that ROBITA_API_KEY starts with 'pat_' "
                "and has not expired or been revoked."
            )
        if response.status_code == 403:
            raise RuntimeError(
                f"403 Forbidden: Either a tool scope is missing or Enterprise Policy P15 "
                f"disables external MCP for your organization. Server response: {response.text}"
            )
        response.raise_for_status()

        body = response.json()
        if body.get("error") is not None:
            raise RuntimeError(f"MCP JSON-RPC error: {body['error']}")
        return body.get("result", {})

    def initialize(self) -> dict[str, Any]:
        """Step 1: Negotiate protocol version and read Robita server capabilities."""
        result = self._rpc(
            "initialize",
            {
                "protocolVersion": self.protocol_version,
                "capabilities": {},
                "clientInfo": {"name": "robita-examples-python", "version": "1.0.0"},
            },
            include_version_header=False,
        )
        negotiated = result.get("protocolVersion")
        if isinstance(negotiated, str) and negotiated:
            self.protocol_version = negotiated
        return result

    def list_tools(self) -> list[dict[str, Any]]:
        """Step 2: List only the tools unlocked by this key's scopes and locks."""
        return list(self._rpc("tools/list").get("tools", []))

    def list_resources(self) -> list[dict[str, Any]]:
        """Optional: List MCP resources (e.g. `robita://projects/<id>`)."""
        return list(self._rpc("resources/list").get("resources", []))

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Step 3: Execute a permitted Robita tool by name with JSON arguments."""
        return self._rpc("tools/call", {"name": name, "arguments": arguments or {}})


def main() -> int:
    parser = argparse.ArgumentParser(description="Connect to Robita via MCP Streamable HTTP")
    parser.add_argument("--url", default=os.environ.get("ROBITA_MCP_URL", DEFAULT_MCP_URL))
    parser.add_argument("--api-key", default=os.environ.get("ROBITA_API_KEY", ""))
    parser.add_argument("--call", help="Optional tool name to call (e.g. robita_whoami)")
    parser.add_argument("--args", default="{}", help="JSON object of arguments for --call")
    args = parser.parse_args()

    if not args.api_key:
        print(
            "Tip: Set ROBITA_API_KEY first:\n"
            "  export ROBITA_API_KEY='pat_your_key_here'\n"
            "  python robita_mcp_client.py --call robita_whoami",
            file=sys.stderr,
        )
        return 1

    with RobitaMcpClient(url=args.url, api_key=args.api_key) as client:
        init = client.initialize()
        print("Connected to Robita MCP:", json.dumps(init.get("serverInfo", {}), indent=2))
        print(f"Negotiated protocolVersion: {client.protocol_version}")

        tools = client.list_tools()
        print(f"\nAvailable tools ({len(tools)}):")
        for tool in tools:
            summary = tool.get("title") or tool.get("description", "")[:80]
            print(f"  - {tool.get('name')}: {summary}")

        if args.call:
            tool_args = json.loads(args.args)
            print(f"\nCalling {args.call}({tool_args})...")
            result = client.call_tool(args.call, tool_args)
            print(json.dumps(result, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
