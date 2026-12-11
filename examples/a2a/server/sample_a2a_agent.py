"""Minimal A2A v1.0 External Peer Agent (Python standard library only).

Exposes canonical A2A v1.0 endpoints so Robita can discover and call this agent
as an external peer (`Settings -> Connected A2A Agents`):
- `GET  /.well-known/agent-card.json`
- `POST /a2a` (`message/send`, `tasks/get`, `tasks/cancel`)
- `POST /v1/message:send` & `GET /v1/tasks/<task_id>`

Run locally:
    python sample_a2a_agent.py --port 8790
    python sample_a2a_agent.py --port 8790 --bearer-token "secret-peer-token"
"""

from __future__ import annotations

import argparse
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class A2AStore:
    def __init__(self, public_url: str, *, bearer_token: str = "") -> None:
        self.public_url = public_url.rstrip("/")
        self.bearer_token = bearer_token
        self._tasks: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def agent_card(self) -> dict[str, Any]:
        return {
            "name": "Sample External Order Status Agent",
            "description": "Reference A2A v1.0 external peer agent that answers Echo/Order queries for Robita.",
            "version": "1.0.0",
            "supportedInterfaces": [
                {
                    "url": f"{self.public_url}/a2a",
                    "protocolBinding": "JSONRPC",
                    "protocolVersion": "1.0",
                },
                {
                    "url": f"{self.public_url}/v1",
                    "protocolBinding": "HTTP+JSON",
                    "protocolVersion": "1.0",
                },
            ],
            "capabilities": {
                "streaming": False,
                "pushNotifications": False,
                "stateTransitionHistory": True,
            },
            "defaultInputModes": ["text/plain"],
            "defaultOutputModes": ["text/plain", "application/json"],
            "skills": [
                {
                    "id": "echo-support",
                    "name": "Echo & Release Checklist Helper",
                    "description": "Demonstrates canonical A2A v1.0 task lifecycle and response artifacts.",
                    "tags": ["example", "support", "a2a-v1"],
                }
            ],
        }

    def handle_message_send(self, params: dict[str, Any]) -> dict[str, Any]:
        msg = params.get("message") or {}
        parts = msg.get("parts") or []
        user_texts = [p.get("text", "") for p in parts if isinstance(p, dict) and isinstance(p.get("text"), str)]
        prompt = "\n".join(t for t in user_texts if t).strip() or "(empty message)"

        task_id = f"task-{uuid.uuid4().hex[:12]}"
        context_id = msg.get("contextId") or f"ctx-{uuid.uuid4().hex[:10]}"
        reply_text = (
            f"[Sample External A2A v1.0 Agent] Received: {prompt!r}. "
            f"Processed cleanly at {_now_iso()}."
        )
        task = {
            "id": task_id,
            "contextId": context_id,
            "status": {
                "state": "TASK_STATE_COMPLETED",
                "timestamp": _now_iso(),
                "message": {
                    "messageId": f"msg-{uuid.uuid4().hex[:12]}",
                    "role": "ROLE_AGENT",
                    "parts": [{"text": reply_text}],
                },
            },
            "artifacts": [
                {
                    "artifactId": f"art-{uuid.uuid4().hex[:8]}",
                    "name": "agent-response",
                    "parts": [{"text": reply_text}],
                }
            ],
        }
        with self._lock:
            self._tasks[task_id] = task
        return task

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self._tasks.get(task_id)

    def cancel_task(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            task = self._tasks.get(task_id)
            if not task:
                return None
            task["status"]["state"] = "TASK_STATE_CANCELLED"
            task["status"]["timestamp"] = _now_iso()
            return task


def make_handler(store: A2AStore):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            return

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("A2A-Version", "1.0")
            self.end_headers()
            self.wfile.write(raw)

        def _authorized(self) -> bool:
            if not store.bearer_token:
                return True
            auth = self.headers.get("Authorization", "")
            return auth == f"Bearer {store.bearer_token}"

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path == "/.well-known/agent-card.json":
                self._send_json(200, store.agent_card())
                return
            if not self._authorized():
                self._send_json(401, {"error": "unauthorized"})
                return
            if path.startswith("/v1/tasks/"):
                task_id = path.removeprefix("/v1/tasks/").strip("/")
                task = store.get_task(task_id)
                if not task:
                    self._send_json(404, {"error": "task_not_found"})
                    return
                self._send_json(200, task)
                return
            if path == "/healthz":
                self._send_json(200, {"ok": True})
                return
            self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            if not self._authorized():
                self._send_json(401, {"error": "unauthorized"})
                return
            path = urlparse(self.path).path
            body = self._read_json()

            if path == "/a2a":
                rpc_id = body.get("id")
                method = body.get("method")
                params = body.get("params") or {}
                if method == "message/send":
                    result = store.handle_message_send(params)
                    self._send_json(200, {"jsonrpc": "2.0", "id": rpc_id, "result": result})
                    return
                if method == "tasks/get":
                    task = store.get_task(str(params.get("id") or ""))
                    if not task:
                        self._send_json(404, {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32001, "message": "Task not found"}})
                        return
                    self._send_json(200, {"jsonrpc": "2.0", "id": rpc_id, "result": task})
                    return
                if method == "tasks/cancel":
                    task = store.cancel_task(str(params.get("id") or ""))
                    if not task:
                        self._send_json(404, {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32001, "message": "Task not found"}})
                        return
                    self._send_json(200, {"jsonrpc": "2.0", "id": rpc_id, "result": task})
                    return
                self._send_json(400, {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": f"Method not found: {method}"}})
                return

            if path == "/v1/message:send":
                self._send_json(200, store.handle_message_send(body))
                return

            self._send_json(404, {"error": "not_found"})

    return Handler


def main() -> int:
    parser = argparse.ArgumentParser(description="Sample external A2A v1.0 peer agent")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--public-url", default="")
    parser.add_argument("--bearer-token", default=os.environ.get("A2A_BEARER_TOKEN", ""))
    args = parser.parse_args()

    public_url = args.public_url or f"http://{args.host}:{args.port}"
    store = A2AStore(public_url=public_url, bearer_token=args.bearer_token)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(store))
    print(f"Sample A2A v1.0 server listening on http://{args.host}:{args.port}")
    print(f"Agent Card: {public_url}/.well-known/agent-card.json")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
