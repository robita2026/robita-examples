"""Runnable A2A v1.0 Client for Robita (and any A2A v1.0 server).

Implements canonical A2A v1.0 ProtoJSON:
- Discovers `GET /.well-known/agent-card.json` (and optional `/api/v1/a2a/card`)
- Sends a message via JSON-RPC (`message/send`) with `ROLE_USER` and member-based `{"text": ...}` part
- Fetches the task status via `tasks/get`

Usage against Robita:
    export ROBITA_API_KEY="pat_..."
    python robita_a2a_client.py --message "Summarize my latest unread project updates"

Usage against local sample server:
    python robita_a2a_client.py --base-url http://127.0.0.1:8790 --rpc-url http://127.0.0.1:8790/a2a --message "Hello A2A"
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


def _headers(token: str) -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "A2A-Version": "1.0",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def discover_card(client: httpx.Client, base_url: str) -> dict[str, Any]:
    url = f"{base_url.rstrip('/')}/.well-known/agent-card.json"
    res = client.get(url, headers={"Accept": "application/json", "A2A-Version": "1.0"})
    res.raise_for_status()
    return res.json()


def rpc_call(client: httpx.Client, rpc_url: str, token: str, method: str, params: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "jsonrpc": "2.0",
        "id": str(uuid.uuid4()),
        "method": method,
        "params": params,
    }
    res = client.post(rpc_url, headers=_headers(token), json=payload)
    res.raise_for_status()
    body = res.json()
    if "error" in body and body["error"] is not None:
        raise RuntimeError(f"A2A JSON-RPC error: {body['error']}")
    return body["result"]


def main() -> int:
    parser = argparse.ArgumentParser(description="Invoke an A2A v1.0 agent (Robita or local peer)")
    parser.add_argument("--base-url", default=os.environ.get("ROBITA_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--rpc-url", default="", help="Override JSON-RPC URL (default: read from AgentCard)")
    parser.add_argument("--token", default=os.environ.get("ROBITA_API_KEY", ""))
    parser.add_argument("--message", default="Hello from external A2A v1.0 client!")
    parser.add_argument("--discover-only", action="store_true")
    args = parser.parse_args()

    with httpx.Client(timeout=60.0) as client:
        card = discover_card(client, args.base_url)
        print("Discovered Agent Card:")
        print(f"  Name: {card.get('name')}")
        print(f"  Version: {card.get('version')}")
        interfaces = card.get("supportedInterfaces") or []
        print(f"  Supported Interfaces: {json.dumps(interfaces, indent=2)}")

        if args.discover_only:
            return 0

        rpc_url = args.rpc_url
        if not rpc_url:
            jsonrpc_iface = next((i for i in interfaces if i.get("protocolBinding") == "JSONRPC"), None)
            rpc_url = (jsonrpc_iface or {}).get("url") or f"{args.base_url.rstrip('/')}/api/v1/a2a"

        if "robita.tech" in args.base_url and not args.token:
            print("Error: set ROBITA_API_KEY or pass --token to invoke tasks on Robita.", file=sys.stderr)
            return 1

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

        task_id = task.get("id")
        if task_id:
            fetched = rpc_call(client, rpc_url, args.token, "tasks/get", {"id": task_id})
            print(f"\nVerified tasks/get state={fetched.get('status', {}).get('state')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
