# Robita MCP Client Examples

Connect Claude Desktop, Cursor, VS Code, n8n, Python, or Node.js to your Robita account over **Streamable HTTP MCP** (`https://chat.robita.tech/api/v1/mcp`).

See the full step-by-step guide in [docs/MCP_TUTORIAL.md](../../docs/MCP_TUTORIAL.md).

## Quickstart

### Python
```bash
cd python
pip install -r requirements.txt
export ROBITA_API_KEY="pat_your_key_here"
python robita_mcp_client.py --call robita_whoami
```

### Node.js (20+, zero dependencies)
```bash
cd node
ROBITA_API_KEY="pat_your_key_here" node robita-mcp-client.mjs robita_whoami
```

### Claude Desktop / Cursor / VS Code
Copy [`claude_desktop_config.json`](./claude_desktop_config.json) and replace `YOUR_ROBITA_API_KEY` (or connect via **OAuth 2.1** directly — Robita advertises `/.well-known/oauth-protected-resource/api/v1/mcp`).
