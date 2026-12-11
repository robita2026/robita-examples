# MCP Tutorial: Connecting External Agents to Robita

![MCP Flow with Robita](./images/mcp-flow.svg)

Robita exposes an **MCP Streamable HTTP** server at **`https://chat.robita.tech/api/v1/mcp`** supporting protocol versions **`2025-11-25`**, **`2025-06-18`**, and stateless **`2026-07-28`**.
External clients such as **Claude Desktop**, **Cursor**, **VS Code**, **n8n**, **Python**, or **Node.js** can securely list and call **79 built-in scoped Robita tools** (`robita_whoami`, `robita_chat`, `search_kb`, `project_list`, `drive_list`, `mail_list`, `mail_send`, `calendar_events_list`, `talk_conversations_list`, and more) plus MCP Resources (`robita://projects/<id>`, `robita://drive/<id>`).

---

## Step 1 — Choose Authentication (API Key or OAuth 2.1)

### Option A: Personal API Key (`pat_...`) — Fastest for Scripts & Desktop Configs
1. Open **Robita (`https://chat.robita.tech`) → Settings → API Keys & Connected Agents**.
2. Click **Create API Key**.
3. Choose:
   - **Name:** e.g. `Claude Desktop` or `Release Script`
   - **Scopes:** grant only what the client needs (e.g. `mcp:self`, `mcp:ask`, `mcp:research`, `mcp:projects-read`)
   - **Lock (optional):** lock the key to a single **Project** or **Workspace**
   - **Expiry & Monthly Credit Limit:** keys with write/send/delete scopes require an expiry (`7`, `30`, `90`, or `365` days) and a monthly credit cap
4. Copy the generated `pat_...` token once and store it securely (`export ROBITA_API_KEY="pat_..."`).

### Option B: OAuth 2.1 with Dynamic Client Registration (Recommended for Apps)
OAuth-capable MCP clients automatically discover Robita's Protected Resource Metadata at:
- `GET https://chat.robita.tech/.well-known/oauth-protected-resource/api/v1/mcp`

Users approve requested scopes on Robita's consent screen and can inspect live usage or click **Revoke** any time under **Settings → Connected External Agents**.

---

## Step 2 — Connect Claude Desktop, Cursor, or VS Code

Add Robita to your MCP client configuration (see [`examples/mcp/claude_desktop_config.json`](../examples/mcp/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "robita": {
      "url": "https://chat.robita.tech/api/v1/mcp",
      "transport": "streamable-http",
      "headers": {
        "Authorization": "Bearer YOUR_ROBITA_API_KEY"
      }
    }
  }
}
```

Restart your client and ask: *"Use Robita's `robita_whoami` tool to confirm which scopes and project lock I am connected with."*

---

## Step 3 — Run the Python Example

[`examples/mcp/python/robita_mcp_client.py`](../examples/mcp/python/robita_mcp_client.py) handles `initialize`, negotiates `MCP-Protocol-Version: 2025-11-25`, lists your scoped tools, and invokes any tool:

```bash
cd examples/mcp/python
pip install -r requirements.txt
export ROBITA_API_KEY="pat_your_key_here"

# Inspect negotiated server capabilities & available tools
python robita_mcp_client.py

# Call a tool
python robita_mcp_client.py --call robita_whoami

# Ask Robita a question inside your account
python robita_mcp_client.py --call robita_chat --args '{"message":"List my top 3 priorities today"}'
```

---

## Step 4 — Run the Zero-Dependency Node.js Example

[`examples/mcp/node/robita-mcp-client.mjs`](../examples/mcp/node/robita-mcp-client.mjs) works on **Node.js 20+** with zero npm packages:

```bash
cd examples/mcp/node
ROBITA_API_KEY="pat_your_key_here" node robita-mcp-client.mjs robita_whoami
```

---

## Step 5 — Raw `curl` Walkthrough

### 1. Initialize Handshake
```bash
curl -sS -X POST https://chat.robita.tech/api/v1/mcp \
  -H "Authorization: Bearer $ROBITA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
      "protocolVersion": "2025-11-25",
      "capabilities": {},
      "clientInfo": { "name": "curl-demo", "version": "1.0.0" }
    }
  }'
```

### 2. List Scoped Tools (pass `MCP-Protocol-Version`)
```bash
curl -sS -X POST https://chat.robita.tech/api/v1/mcp \
  -H "Authorization: Bearer $ROBITA_API_KEY" \
  -H "Content-Type: application/json" \
  -H "MCP-Protocol-Version: 2025-11-25" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}'
```

### 3. Call `robita_whoami`
```bash
curl -sS -X POST https://chat.robita.tech/api/v1/mcp \
  -H "Authorization: Bearer $ROBITA_API_KEY" \
  -H "Content-Type: application/json" \
  -H "MCP-Protocol-Version: 2025-11-25" \
  -d '{
    "jsonrpc": "2.0",
    "id": 3,
    "method": "tools/call",
    "params": { "name": "robita_whoami", "arguments": {} }
  }'
```

---

## Safety & Governance Built In
- **Human Approval Cards:** High-risk actions (`mail_send`, `mail_reply`, `mail_delete`, `talk_send_message`, `calendar_attendee_invite`, `share_create`, `contacts_delete`) pause with an approval card inside Robita instead of executing silently.
- **Fair Queue & Resource Protection:** Heavy MCP tools run via Robita's `LANE_EXTERNAL` fair queue and worker pool with per-key rate limits and credit budgets.
- **Enterprise Policy `P15`:** Company administrators can enable/disable external MCP clients and personal API keys or cap keys per user in **Enterprise Console → MCP & API Keys**.
