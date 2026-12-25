"""Find a file in RDrive and let Robita answer a question about it.

    export ROBITA_API_KEY="rbk_..."      permissions: mcp:drive-read and mcp:ask
    python ask_about_a_file.py "offer" "Until when is this offer valid?"
"""

from __future__ import annotations

import sys
import time

import httpx

from robita_mcp_client import RobitaMcp, connect, text_of

DONE = {"completed", "failed", "cancelled", "canceled"}


def ask(robita: RobitaMcp, question: str, timeout: float = 300) -> str:
    """Start a run, then look every few seconds until the answer is there."""
    task = robita.call("robita_chat", query=question)["structuredContent"]["taskId"]
    end, told = time.monotonic() + timeout, False
    while time.monotonic() < end:
        time.sleep(3)
        run = robita.call("robita_task_status", taskId=task)["structuredContent"]
        if run["status"] == "awaiting_approval" and not told:
            told = True
            print("Robita waits for your OK. Open Robita, the request is in the notifications.", file=sys.stderr)
        if run["status"] in DONE:
            if run["status"] != "completed":
                raise RuntimeError(f"The run ended as {run['status']}.")
            return run["answer"]
    raise RuntimeError(f"No answer yet. Look again later with robita_task_status, taskId {task}.")


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        robita = connect()
        files = [f for f in robita.call("drive_search", query=sys.argv[1])["structuredContent"]["items"] if not f["isDir"]]
        if not files:
            raise RuntimeError("No file found.")
        print(f"File: {files[0]['name']}")
        content = text_of(robita.call("drive_read_file", itemId=files[0]["id"]))
        print(ask(robita, f"{sys.argv[2]}\n\nAnswer only from this file, {files[0]['name']}:\n\n{content}"))
    except (httpx.HTTPError, RuntimeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
