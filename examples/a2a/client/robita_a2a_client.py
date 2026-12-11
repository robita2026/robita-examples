"""Runnable A2A v1.0 Client for Robita (and any A2A v1.0 Agent).

=============================================================================
QUICK START & TIPS
=============================================================================
- Against Robita Cloud:
    export ROBITA_API_KEY="pat_your_key_here"
    python robita_a2a_client.py --discover-only
    python robita_a2a_client.py --message "Summarize my open tasks"

- Against the included local sample A2A server (no login needed):
    python ../server/sample_a2a_agent.py --port 8790   # terminal 1
    python robita_a2a_client.py \\
      --base-url http://127.0.0.1:8790 \\
      --rpc-url http://127.0.0.1:8790/a2a \\
      --message "Hello A2A"                            # terminal 2

Important A2A v1.0 rules (https://a2a-protocol.org/latest/):
  1. Send header `A2A-Version: 1.0`.
  2. Set `message.role` to `"ROLE_USER"` (SCREAMING_SNAKE_CASE ProtoJSON enum).
  3. Set parts as `[{"text": "..."}]` (member-based polymorphism, no legacy `kind`).
=============================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://chat.robita.tech"


def _build_headers(token: str) -> dict[str, str]:
    """Build standard A2A v1.0 HTTP headers with optional Bearer credentials."""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "A2A-Version": "1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def discover_card(client: httpx.Client, base_url: str) -> dict[str, Any]:
    """Step 1: Fetch the standard A2A discovery card (`/.well-known/agent-card.json`)."""
    card_url = f"{base_url.rstrip('/')}/.well-known/agent-card.json"
    response = client.get(card_url, headers={"Accept": "application/json", "A2A-Version": "1.0"})
    response.raise_for_status()
    return response.json()


def rpc_call(
    client: httpx.Client,
    rpc_url: str,
    token: str,
    method: str,
    params: dict[str, Any],
) -> dict[str, Any]:
    """Step 2: Send an A2A v1.0 JSON-RPC 2.0 request (`message/send`, `tasks/get`, etc.)."""
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": method,
        "params": params,
    }
    response = client.post(rpc_url, headers=_build_headers(token), json=payload)

    if response.status_code == 401:
        raise RuntimeError("401 Unauthorized: pass --token or set ROBITA_API_KEY='pat_...'.")
    if response.status_code == 403:
        raise RuntimeError(
            f"403 Forbidden: blocked by Enterprise Policy P13/P16 or missing scope. "
            f"Details: {response.text}"
        )
    response.raise_for_status()

    body = response.json()
    if body.get("error") is not None:
        raise RuntimeError(f"A2A JSON-RPC error: {body['error']}")
    return body["result"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Invoke an A2A v1.0 agent (Robita or local peer)")
    parser.add_argument("--base-url", default=os.environ.get("ROBITA_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--rpc-url", default="", help="Override JSON-RPC URL (default: from Agent Card)")
    parser.add_argument("--token", default=os.environ.get("ROBITA_API_KEY", ""))
    parser.add_argument("--message", default="Hello from external A2A v1.0 client!")
    parser.add_argument("--discover-only", action="store_true", help="Only print the Agent Card and exit")
    args = parser.parse_args()

    with httpx.Client(timeout=60.0) as client:
        # 1. Discover Agent Card (no auth needed for /.well-known/agent-card.json).
        card = discover_card(client, args.base_url)
        print("Discovered Agent Card:")
        print(f"  Name: {card.get('name')}")
        print(f"  Version: {card.get('version')}")
        interfaces = card.get("supportedInterfaces") or []
        print(f"  Supported Interfaces: {json.dumps(interfaces, indent=2)}")

        if args.discover_only:
            return 0

        # 2. Pick the JSON-RPC URL advertised by the Agent Card unless overridden.
        rpc_url = args.rpc_url
        if not rpc_url:
            jsonrpc_iface = next((i for i in interfaces if i.get("protocolBinding") == "JSONRPC"), None)
            rpc_url = (jsonrpc_iface or {}).get("url") or f"{args.base_url.rstrip('/')}/api/v1/a2a"

        # Detect Robita public hostname cleanly without regex.
        hostname = httpx.URL(args.base_url).host or ""
        if hostname.endswith("robita.tech") and not args.token:
            print(
                "Tip: Connecting to Robita requires a token. Set ROBITA_API_KEY or pass --token.",
                file=sys.stderr,
            )
            return 1

        # 3. Submit a task via A2A v1.0 `message/send`.
        task = rpc_call(
            client,
            rpc_url,
            args.token,
            "message/send",
            {
                "message": {
                    "messageId": str(uuid.uuid4()),
                    "role": "ROLE_USER",
                    "parts": [{"text": args.message}],
                }
            },
        )
        print("\nTask Result:")
        print(json.dumps(task, indent=2))

        # 4. Poll/verify persisted task state using `tasks/get`.
        task_id = task.get("id")
        if task_id:
            fetched = rpc_call(client, rpc_url, args.token, "tasks/get", {"id": task_id})
            print(f"\nVerified tasks/get state={fetched.get('status', {}).get('state')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
