# MCP Tutorial: Connecting External Agents to Robita

![MCP Flow with Robita](./images/mcp-flow.svg)

Robita exposes an **MCP Streamable HTTP** server at **`https://chat.robita.tech/api/v1/mcp`** supporting protocol versions **`2025-11-25`**, **`2025-06-18`**, and stateless **`2026-07-28`**.
External clients such as **Claude Desktop**, **Cursor**, **VS Code**, **n8n**, **Python**, or **Node.js** can securely list and call **79 built-in scoped Robita tools** (`robita_whoami`, `robita_chat`, `search_kb`, `project_list`, `drive_list`, `mail_list`, `mail_send`, `calendar_events_list`, `talk_conversations_list`, and more) plus MCP Resources (`robita://projects/<id>`, `robita://drive/<id>`).

---

## Before You Start

- Have a **Robita** account at `https://chat.robita.tech`.
- For Python: Python 3.10+ (`pip install -r examples/mcp/python/requirements.txt`).
- For Node.js: Node.js 20+ (no npm install required).
- If you belong to an **Enterprise company**, confirm external MCP / API Keys are enabled under **Enterprise Console → Policy P15**.

---

## Step 1 — Choose Authentication (API Key or OAuth 2.1)

### Option A: Personal API Key (`pat_...`) — Fastest for Scripts & Desktop Configs
1. Open **Robita (`https://chat.robita.tech`) → Settings → API Keys & Connected Agents**.
2. Click **Create API Key**.
3. Choose:
   - **Name:** e.g. `Claude Desktop` or `Release Script`
   - **Scopes:** grant only what the client needs (start with `mcp:self` and `mcp:ask`)
   - **Lock (optional):** lock the key to a single **Project** or **Workspace**
   - **Expiry & Monthly Credit Limit:** keys with write/send/delete scopes require an expiry (`7`, `30`, `90`, or `365` days) and a monthly credit cap
4. Copy the generated `pat_...` token once and export it:
   ```bash
   export ROBITA_API_KEY="pat_your_key_here"
   ```

### Option B: OAuth 2.1 with Dynamic Client Registration (Recommended for Third-Party Apps)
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

> **Tip:** Restart Claude Desktop / Cursor completely after saving the config, then start with a safe smoke prompt: *"Call `robita_whoami` to verify my connection and active scopes."*

---

## Step 3 — Run the Python Example

[`examples/mcp/python/robita_mcp_client.py`](../examples/mcp/python/robita_mcp_client.py) handles `initialize`, negotiates `MCP-Protocol-Version: 2025-11-25`, lists your scoped tools, and invokes any tool:

```bash
cd examples/mcp/python
pip install -r requirements.txt
export ROBITA_API_KEY="pat_your_key_here"

# 1. Inspect negotiated server capabilities & available tools
python robita_mcp_client.py

# 2. Verify key scopes, locks, and remaining monthly credits
python robita_mcp_client.py --call robita_whoami

# 3. Ask Robita a question inside your account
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

## Troubleshooting & Common Errors

| HTTP / JSON-RPC Error | Cause | How to Fix |
|---|---|---|
| `401 Unauthorized` | Missing, revoked, or expired `pat_...` token | Create a new API key in **Settings → API Keys** and export `ROBITA_API_KEY`. |
| `403 policy_denied` (`P15`) | Organization policy disables external MCP or API keys | Ask your company admin to allow MCP/API Keys in **Enterprise Console → MCP (`P15`)**. |
| `400` (`-32020`) | Missing `MCP-Protocol-Version` header after `initialize` | Always pass `MCP-Protocol-Version: 2025-11-25` on `tools/list` and `tools/call`. |
| `credential_lock_mismatch` | Tool called outside the key's locked Project/Workspace | Pass the locked project ID or create a key with the scope you need. |
| Tool returns `pending_approval` | High-risk action (`mail_send`, `share_create`, `contacts_delete`) | Open Robita in your browser and approve or edit the pending action card. |

---

## Safety & Governance Built In
- **Human Approval Cards:** High-risk actions pause with an approval card inside Robita instead of executing silently.
- **Fair Queue & Resource Protection:** Heavy MCP tools run via Robita's `LANE_EXTERNAL` fair queue and worker pool with per-key rate limits and credit budgets.
