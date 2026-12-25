"""Give a task to an A2A 1.0 agent: Robita, or the sample agent in ../server.

    python robita_a2a_client.py --card                         show what the agent can do
    python robita_a2a_client.py "Where is order 1042?"         ask and wait
    python robita_a2a_client.py --stream "slow: order 1042"    follow a long task live
    python robita_a2a_client.py --stream --cancel-after 3 "slow: order 1042"

Without --agent it talks to Robita and needs ROBITA_API_KEY with the permission a2a:invoke.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import uuid
from typing import Any, Iterator
from urllib.parse import urlsplit

import httpx

ROBITA = "https://chat.robita.tech"
WAITING = {
    "TASK_STATE_AUTH_REQUIRED": "Waiting for the owner. Open Robita, the request is in the notifications.",
    "TASK_STATE_INPUT_REQUIRED": "The agent has a question. Send the answer as a new message.",
}


class A2AClient:
    def __init__(self, agent: str, key: str = "") -> None:
        self.agent = agent.rstrip("/")
        self.http = httpx.Client(timeout=httpx.Timeout(30, read=600), headers={"A2A-Version": "1.0"})
        self.card = self.http.get(f"{self.agent}/.well-known/agent-card.json").raise_for_status().json()
        self.url = next((i["url"] for i in self.card["supportedInterfaces"]
                         if i["protocolBinding"] == "JSONRPC" and i["protocolVersion"] == "1.0"), "")
        if not self.url:
            raise RuntimeError("This agent does not offer A2A 1.0 over JSON-RPC.")
        # A card may name any address. The key goes only to the agent you chose.
        if key and urlsplit(self.url)[:2] == urlsplit(self.agent)[:2]:
            self.http.headers["Authorization"] = f"Bearer {key}"

    @staticmethod
    def _body(method: str, params: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": method, "params": params}

    @staticmethod
    def _result(answer: dict[str, Any]) -> dict[str, Any]:
        if "error" in answer:
            raise RuntimeError(f"{answer['error'].get('message')} (code {answer['error'].get('code')})")
        return answer["result"]

    def call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        return self._result(self.http.post(self.url, json=self._body(method, params)).raise_for_status().json())

    @staticmethod
    def message(text: str) -> dict[str, Any]:
        return {"message": {"messageId": str(uuid.uuid4()), "role": "ROLE_USER", "parts": [{"text": text}]}}

    def send(self, text: str) -> dict[str, Any]:
        return self.call("SendMessage", self.message(text))

    def stream(self, text: str) -> Iterator[dict[str, Any]]:
        body = self._body("SendStreamingMessage", self.message(text))
        with self.http.stream("POST", self.url, json=body, headers={"Accept": "text/event-stream"}) as response:
            response.raise_for_status()
            if "text/event-stream" not in response.headers.get("content-type", ""):
                yield self._result(json.loads(response.read()))
                return
            for line in response.iter_lines():
                if line.startswith("data:"):
                    yield self._result(json.loads(line[5:]))

    def cancel(self, task_id: str) -> dict[str, Any]:
        return self.call("CancelTask", {"id": task_id})


def text_of(holder: dict[str, Any] | None) -> str:
    return "".join(p.get("text", "") for p in (holder or {}).get("parts", []))


def show_state(status: dict[str, Any]) -> None:
    state = status["state"]
    print(f"[{state.removeprefix('TASK_STATE_').lower()}] {WAITING.get(state) or text_of(status.get('message'))}".rstrip())


def show_task(task: dict[str, Any]) -> None:
    show_state(task["status"])
    for artifact in task.get("artifacts") or []:
        print(text_of(artifact))


def follow(client: A2AClient, text: str, cancel_after: float) -> None:
    def cancel(task_id: str) -> None:
        try:
            client.cancel(task_id)
        except (httpx.HTTPError, RuntimeError) as error:  # for example: it has just finished
            print(f"Not canceled: {error}", file=sys.stderr)

    timer = None
    try:
        for event in client.stream(text):
            if "task" in event:
                task_id = event["task"]["id"]
                print(f"Task {task_id}")
                show_task(event["task"])
                if cancel_after and timer is None:
                    timer = threading.Timer(cancel_after, cancel, [task_id])
                    timer.start()
            elif "statusUpdate" in event:
                show_state(event["statusUpdate"]["status"])
            elif "artifactUpdate" in event:
                print(text_of(event["artifactUpdate"]["artifact"]))
            elif "message" in event:
                print(text_of(event["message"]))
    finally:
        if timer:
            timer.cancel()


def main() -> int:
    parser = argparse.ArgumentParser(description="Give a task to an A2A 1.0 agent")
    parser.add_argument("text", nargs="?", default="")
    parser.add_argument("--agent", default=ROBITA, help="address of the agent (default: Robita)")
    parser.add_argument("--card", action="store_true", help="only show the agent card")
    parser.add_argument("--stream", action="store_true", help="follow the task live")
    parser.add_argument("--cancel-after", type=float, default=0, metavar="SECONDS",
                        help="with --stream: cancel the task after this time")
    args = parser.parse_args()
    if not args.card and not args.text:
        parser.error("Write what the agent should do, or use --card.")
    key = os.environ.get("ROBITA_API_KEY" if args.agent.rstrip("/") == ROBITA else "A2A_BEARER_TOKEN", "")
    if args.agent.rstrip("/") == ROBITA and not args.card and not key:
        parser.error("Set ROBITA_API_KEY first. See docs/A2A_TUTORIAL.md.")
    try:
        client = A2AClient(args.agent, key)
        if args.card:
            print(json.dumps(client.card, indent=2, ensure_ascii=False))
        elif args.stream:
            follow(client, args.text, args.cancel_after)
        else:
            result = client.send(args.text)
            if "task" in result:
                show_task(result["task"])
            else:
                print(text_of(result["message"]))
    except (httpx.HTTPError, RuntimeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
