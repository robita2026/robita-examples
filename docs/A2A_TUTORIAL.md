# A2A v1.0 Tutorial: Agent2Agent Communication with Robita

![A2A v1.0 Bidirectional Flow](./images/a2a-flow.svg)

Robita implements the **Agent2Agent (A2A) v1.0** specification (`https://a2a-protocol.org/latest/`) with canonical ProtoJSON camelCase payloads, member-based `Part` polymorphism (`{"text": "..."}`), `ROLE_USER` / `ROLE_AGENT` enums, and `A2A-Version: 1.0` headers.

Robita works on **both sides** of A2A:
1. **Inbound:** External agents discover Robita's Agent Card and send tasks to your Robita account (with your permission/key).
2. **Outbound:** Robita discovers your custom or third-party A2A servers (`Settings → Connected A2A Agents`) and delegates subtasks safely with SSRF pinning, delegation-depth loop guards, and credit caps.

---

## Before You Start

- Start **locally first** using Python 3.10+ (zero external server dependencies) to verify A2A handshakes end to end.
- To connect **outbound to Robita Cloud**, create a Personal API Key (`pat_...`) under **Settings → API Keys & Connected Agents**.
- To let Robita call **your own server**, expose your agent over **HTTPS** with a Bearer token so Robita's IP-pinned outbound transport can validate it safely.

---

## Endpoints Overview

| Purpose | Method & Path | Auth |
|---|---|---|
| Public Platform Agent Card | `GET https://chat.robita.tech/.well-known/agent-card.json` | None |
| Authenticated Extended Card | `GET https://chat.robita.tech/api/v1/a2a/card` | Bearer token / API key |
| Per-Agent Public Card | `GET https://chat.robita.tech/api/v1/a2a/agents/<slug>/.well-known/agent-card.json` | None (if public) |
| JSON-RPC 2.0 Binding | `POST https://chat.robita.tech/api/v1/a2a` | Bearer token / API key |
| HTTP+JSON REST Send | `POST https://chat.robita.tech/api/v1/a2a/v1/message:send` | Bearer token / API key |
| HTTP+JSON SSE Stream | `POST https://chat.robita.tech/api/v1/a2a/v1/message:stream` | Bearer token / API key |
| List / Get / Cancel Tasks | `GET /api/v1/a2a/v1/tasks[/<id>]`, `POST .../tasks/<id>:cancel` | Bearer token / API key |

---

## Step 1 — Discover Robita's Agent Card (No Auth Required)

```bash
curl -sS https://chat.robita.tech/.well-known/agent-card.json | python3 -m json.tool
```

The Agent Card lists `supportedInterfaces` (`JSONRPC` and `HTTP+JSON`), `capabilities`, `skills`, and `securitySchemes`.

---

## Step 2 — Send a Task to Robita Using Python

Use [`examples/a2a/client/robita_a2a_client.py`](../examples/a2a/client/robita_a2a_client.py):

```bash
cd examples/a2a/client
pip install -r requirements.txt
export ROBITA_API_KEY="pat_your_key_here"

# Discover card only (safe read-only test)
python robita_a2a_client.py --discover-only

# Send message/send + verify with tasks/get
python robita_a2a_client.py --message "Give me a crisp summary of Project Phoenix"
```

### Canonical A2A v1.0 JSON-RPC Request (`POST /api/v1/a2a`)
```json
{
  "jsonrpc": "2.0",
  "id": "req-1",
  "method": "message/send",
  "params": {
    "message": {
      "messageId": "msg-101",
      "role": "ROLE_USER",
      "parts": [
        { "text": "Summarize today's notes in Workspace Alpha" }
      ]
    }
  }
}
```
> **Important A2A v1.0 Tip:** Include header `A2A-Version: 1.0`, use `"role": "ROLE_USER"`, and write parts as `[{"text": "..."}]` (do **not** use legacy v0.3 `kind: "text"`).

---

## Step 3 — Run Your Own External A2A v1.0 Peer Agent

We provide a zero-dependency Python A2A v1.0 server at [`examples/a2a/server/sample_a2a_agent.py`](../examples/a2a/server/sample_a2a_agent.py). Edit `handle_user_prompt(prompt)` to wire in your own API, CRM, or database.

### 1. Start the Server Locally
```bash
python examples/a2a/server/sample_a2a_agent.py --port 8790
```

### 2. Test It Locally with the Client
```bash
python examples/a2a/client/robita_a2a_client.py \
  --base-url http://127.0.0.1:8790 \
  --rpc-url http://127.0.0.1:8790/a2a \
  --message "Check release readiness for v1.4"
```

### 3. Deploy with Hardened Docker & Connect to Robita
Build and run [`examples/a2a/server/Dockerfile`](../examples/a2a/server/Dockerfile) with a public HTTPS URL (e.g. behind Caddy, Nginx, or Cloudflare Tunnel):
```bash
cd examples/a2a/server
docker build -t sample-a2a-agent:1.0.0 .
docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges:true \
  --pids-limit=64 --memory=256m -e A2A_BEARER_TOKEN="choose-a-strong-secret" \
  -p 8790:8790 sample-a2a-agent:1.0.0
```
Then inside **Robita**:
1. Open **Settings → Connected A2A Agents**.
2. Enter your HTTPS base URL (`https://a2a.yourdomain.com`) and optional bearer credential.
3. Click **Test Peer** — Robita fetches `/.well-known/agent-card.json` safely over an IP-pinned SSRF-protected transport and registers the agent's skills for your assistant.

---

## Troubleshooting & Common Errors

| Issue | Likely Cause | Fix |
|---|---|---|
| `403 policy_denied` (`P13` / `P16`) | Organization policy disables inbound or outbound A2A | Ask your admin to allow A2A (or your domain) in **Enterprise Console → A2A (`P16`)**. |
| `400` validation error on `parts` | Legacy v0.3 `{"kind": "text", "text": "..."}` used | Remove `kind` and send canonical v1.0 `{"text": "..."}` with `"role": "ROLE_USER"`. |
| **Test Peer** fails in Settings | Local `http://127.0.0.1` or private LAN IP entered | Robita blocks private/loopback SSRF targets; expose your peer on public HTTPS (e.g. Cloudflare Tunnel). |
| `a2a_loop_detected` | Agent delegation depth limit reached | Ensure agents do not recursively delegate back to Robita without stopping criteria. |
