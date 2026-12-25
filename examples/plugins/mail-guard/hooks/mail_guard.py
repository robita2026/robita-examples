"""Runs before each tool call. Stops mail to addresses outside allowed-domains.txt.

Robita sends one JSON object on standard input. No output means "no objection";
Robita then still asks the person where it always asks.
"""

import json
import sys
from email.utils import getaddresses
from pathlib import Path

# A reply does not show its recipients to the hook, so it cannot be checked.
REPLIES = {"mail_reply"}


def allowed_domains() -> set[str]:
    lines = Path(__file__).with_name("allowed-domains.txt").read_text(encoding="utf-8").splitlines()
    return {line.strip().lower() for line in lines if line.strip() and not line.startswith("#")}


def reason_to_stop(tool_name: str, tool_input: dict) -> str:
    """The reason, or an empty text when the call may go on."""
    if tool_name in REPLIES:
        return "Mail guard cannot see who gets a reply. Write a new mail with the address instead."
    if "mail" not in tool_name or "send" not in tool_name or tool_name.endswith("_status"):
        return ""
    values = []
    for field in ("to", "cc", "bcc"):
        value = tool_input.get(field) or []
        values += [value] if isinstance(value, str) else [str(item) for item in value]
    addresses = [address.lower() for _, address in getaddresses(values)]
    if not addresses:
        return "Mail guard found no recipient it can check."
    allowed = allowed_domains()
    outside = [address or "(unreadable)" for address in addresses if address.rpartition("@")[2] not in allowed]
    return f"Mail guard: not on the list of allowed companies: {', '.join(outside)}." if outside else ""


def main() -> None:
    event = json.load(sys.stdin)
    try:
        reason = reason_to_stop(event["tool_name"], event.get("tool_input") or {})
    except Exception as error:  # a crash would count as "no objection"
        reason = f"Mail guard could not check this call ({type(error).__name__})."
    if reason:
        print(json.dumps({"decision": "deny", "reason": reason}))


if __name__ == "__main__":
    main()
