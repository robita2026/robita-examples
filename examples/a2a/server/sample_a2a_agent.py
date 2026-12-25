"""A small A2A 1.0 agent. Python standard library only.

Start it:            python sample_a2a_agent.py
Try a long task:     send a message that contains the word "slow"
Let Robita ask it:   see docs/A2A_TUTORIAL.md, "Let Robita ask your agent"

Put your own logic into `answer()`. Everything else is the protocol.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Iterator

ORDERS = {"1042": "shipped, arrives on Friday", "1043": "waiting for payment"}
FINAL = {"TASK_STATE_COMPLETED", "TASK_STATE_CANCELED", "TASK_STATE_FAILED"}
MAX_BODY = 1_000_000


def answer(text: str) -> str:
    """Your business logic. This sample looks up made-up orders."""
    for number, state in ORDERS.items():
        if number in text:
            return f"Order {number}: {state}."
    return f"I know the orders {', '.join(ORDERS)}. You wrote: {text}"


class RpcError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


class Agent:
    def __init__(self, public_url: str, token: str, step_seconds: float) -> None:
        self.public_url, self.token, self.step_seconds = public_url.rstrip("/"), token, step_seconds
        self.tasks: dict[str, dict[str, Any]] = {}
        self.changed = threading.Condition()

    def card(self) -> dict[str, Any]:
        card: dict[str, Any] = {
            "name": "Order status (sample)",
            "description": "Answers questions about made-up orders.",
            "version": "2.0.0",
            "supportedInterfaces": [
                {"url": f"{self.public_url}/a2a", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"}],
            "capabilities": {"streaming": True, "pushNotifications": False},
            "defaultInputModes": ["text/plain"],
            "defaultOutputModes": ["text/plain"],
            "skills": [{"id": "order-status", "name": "Order status", "description": "Says where an order is.",
                        "tags": ["orders"], "examples": ["Where is order 1042?"]}],
        }
        if self.token:
            card["securitySchemes"] = {"bearer": {"httpAuthSecurityScheme": {"scheme": "Bearer"}}}
            card["securityRequirements"] = [{"schemes": {"bearer": {"list": []}}}]
        return card

    def _set(self, task: dict[str, Any], state: str, text: str = "") -> bool:
        """Change the state. A finished task never changes again."""
        with self.changed:
            if task["status"]["state"] in FINAL:
                return False
            status: dict[str, Any] = {"state": state, "timestamp": datetime.now(timezone.utc).isoformat()}
            if text:
                status["message"] = {"messageId": str(uuid.uuid4()), "role": "ROLE_AGENT", "parts": [{"text": text}]}
            task["status"] = status
            self.changed.notify_all()
            return True

    def _work(self, task: dict[str, Any], text: str) -> None:
        try:
            for step in range(1, 5 if "slow" in text.lower() else 1):
                if not self._set(task, "TASK_STATE_WORKING", f"Step {step} of 4"):
                    return
                threading.Event().wait(self.step_seconds)
            result = answer(text)
            with self.changed:
                if task["status"]["state"] not in FINAL:
                    task["artifacts"] = [{"artifactId": "answer", "name": "answer", "parts": [{"text": result}]}]
            self._set(task, "TASK_STATE_COMPLETED")
        except Exception:  # the caller must hear about a failure, without its details
            self._set(task, "TASK_STATE_FAILED", "The agent could not finish this task.")
            raise

    def start(self, params: dict[str, Any]) -> dict[str, Any]:
        message = params.get("message") or {}
        text = "\n".join(p["text"] for p in message.get("parts") or [] if isinstance(p.get("text"), str)).strip()
        if not text:
            raise RpcError(-32602, "The message needs a text part.")
        if message.get("taskId"):
            raise RpcError(-32004, "This sample starts a new task for each message.")
        task = {"id": str(uuid.uuid4()), "contextId": message.get("contextId") or str(uuid.uuid4()),
                "status": {"state": "TASK_STATE_SUBMITTED"}}
        self.tasks[task["id"]] = task
        threading.Thread(target=self._work, args=(task, text), daemon=True).start()
        return task

    def find(self, params: dict[str, Any]) -> dict[str, Any]:
        task = self.tasks.get(str(params.get("id")))
        if task is None:
            raise RpcError(-32001, "Task not found")
        return task

    def wait(self, task: dict[str, Any]) -> dict[str, Any]:
        with self.changed:
            self.changed.wait_for(lambda: task["status"]["state"] in FINAL)
            return task

    def cancel(self, params: dict[str, Any]) -> dict[str, Any]:
        task = self.find(params)
        if not self._set(task, "TASK_STATE_CANCELED"):
            raise RpcError(-32002, "The task has already ended.")
        return task

    def events(self, task: dict[str, Any]) -> Iterator[dict[str, Any]]:
        """First the task, then every new state, then the answer."""
        ids = {"taskId": task["id"], "contextId": task["contextId"]}
        with self.changed:
            seen = task["status"]
            first = json.loads(json.dumps(task))
        yield {"task": first}
        while seen["state"] not in FINAL:
            with self.changed:
                self.changed.wait_for(lambda: task["status"] is not seen)
                seen = task["status"]
            if seen["state"] == "TASK_STATE_COMPLETED":
                yield {"artifactUpdate": {**ids, "artifact": task["artifacts"][0], "lastChunk": True}}
            yield {"statusUpdate": {**ids, "status": seen}}


def handler_for(agent: Agent) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_: object) -> None:
            pass

        def _json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:
            if self.path == "/.well-known/agent-card.json":
                self._json(200, agent.card())
            elif self.path == "/healthz":
                self._json(200, {"ok": True})
            else:
                self._json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            sent = self.headers.get("Authorization", "")
            if agent.token and not hmac.compare_digest(sent.encode(), f"Bearer {agent.token}".encode()):
                return self._json(401, {"error": "unauthorized"})
            if self.path != "/a2a":
                return self._json(404, {"error": "not_found"})
            size = int(self.headers.get("Content-Length") or 0)
            if size > MAX_BODY:
                return self._json(413, {"error": "too_large"})
            rpc_id = None
            try:
                try:
                    body = json.loads(self.rfile.read(size))
                    rpc_id, method, params = body.get("id"), body.get("method"), body.get("params") or {}
                except (ValueError, AttributeError):
                    raise RpcError(-32700, "The body is not a JSON-RPC request.") from None
                if self.headers.get("A2A-Version") != "1.0":
                    raise RpcError(-32009, "Send the header A2A-Version: 1.0")
                if method == "SendStreamingMessage":
                    return self._stream(rpc_id, agent.start(params))
                if method == "SendMessage":
                    task = agent.start(params)
                    if not (params.get("configuration") or {}).get("returnImmediately"):
                        agent.wait(task)
                    result: dict[str, Any] = {"task": task}
                elif method == "GetTask":
                    result = agent.find(params)
                elif method == "CancelTask":
                    result = agent.cancel(params)
                else:
                    raise RpcError(-32601, f"Unknown method: {method}")
                self._json(200, {"jsonrpc": "2.0", "id": rpc_id, "result": result})
            except RpcError as error:
                self._json(200, {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": error.code, "message": str(error)}})

        def _stream(self, rpc_id: Any, task: dict[str, Any]) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            for event in agent.events(task):
                self.wfile.write(f"data: {json.dumps({'jsonrpc': '2.0', 'id': rpc_id, 'result': event})}\n\n".encode())
                self.wfile.flush()

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description="A small A2A 1.0 agent")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--public-url", default="", help="the https address other agents use")
    parser.add_argument("--step-seconds", type=float, default=2.0, help="length of one step of a slow task")
    args = parser.parse_args()
    token = os.environ.get("A2A_BEARER_TOKEN", "")
    if args.host not in ("127.0.0.1", "localhost") and not token:
        parser.error("Set A2A_BEARER_TOKEN before you open the agent to other computers.")
    server = ThreadingHTTPServer((args.host, args.port), BaseHTTPRequestHandler)
    url = args.public_url or f"http://{args.host}:{server.server_port}"
    server.RequestHandlerClass = handler_for(Agent(url, token, args.step_seconds))
    print(f"Agent card: {url}/.well-known/agent-card.json", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    main()
