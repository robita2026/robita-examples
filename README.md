# Robita Developer Examples, SDK & Public Guides

Welcome to the official **Robita** public developer repository (`https://github.com/robita2026/robita-examples`).

Everything here is self-contained, runnable, and follows Robita's open protocol standards:
- **Model Context Protocol (MCP)** — Connect Claude Desktop, Cursor, VS Code, n8n, Python, or Node.js to your Robita account over Streamable HTTP (`2025-11-25`, `2025-06-18`, `2026-07-28`).
- **Agent2Agent Protocol (A2A v1.0)** — Bidirectional A2A (`https://a2a-protocol.org/latest/`) with Agent Card discovery, JSON-RPC 2.0, HTTP+JSON REST, SSE streaming, and peer registration.
- **Agent Plugins v1.0 (`https://agent-plugins.org`) & VS Code Kit** — Build, validate, Ed25519-sign, and deploy declarative skills, scoped RTalk channel bots, sealed HTML UIs, or isolated remote MCP Docker servers to **Robita Markt** and **[Robita.Tech Lab](https://robita.tech/lab)**.

![Robita Architecture Overview](./docs/images/architecture-overview.svg)

---

## Quick Navigation

| What do you want to build? | Start Tutorial | Runnable Code |
|---|---|---|
| **Connect an external agent to your Robita account (MCP)** | [MCP Tutorial (Step-by-Step)](./docs/MCP_TUTORIAL.md) | [`examples/mcp/`](./examples/mcp/) (`python/`, `node/`, `claude_desktop_config.json`) |
| **Connect agents via A2A v1.0 (Client + Server)** | [A2A v1.0 Tutorial (Step-by-Step)](./docs/A2A_TUTORIAL.md) | [`examples/a2a/`](./examples/a2a/) (`client/`, `server/` + hardened `Dockerfile`) |
| **Build a custom Robita Plugin or RTalk Bot in VS Code** | [Plugin Development Guide](./docs/PLUGIN_DEVELOPMENT.md) | [`tools/robita-plugin-sdk/`](./tools/robita-plugin-sdk/) + [`examples/plugins/`](./examples/plugins/) |
| **Customer Service RTalk Bot Example (`acmenova-customer-service`)** | [AcmeNova Example README](./examples/plugins/acmenova-customer-service/README.md) | [`examples/plugins/acmenova-customer-service/`](./examples/plugins/acmenova-customer-service/) |
| **Custom Code MCP Plugin in Isolated Docker (`mcp-docker-starter`)** | [Plugin Development Guide §5](./docs/PLUGIN_DEVELOPMENT.md#5-running-a-remote-mcp-server-hardened-docker) | [`examples/plugins/mcp-docker-starter/`](./examples/plugins/mcp-docker-starter/) |

---

## Live Platform Previews

### Robita Platform (`https://robita.tech`)
![Robita Platform Landing](./docs/images/robita-home.png)

### Robita.Tech Lab Public Plugin Showcase (`https://robita.tech/lab`)
![Robita Tech Lab Public Showcase](./docs/images/robita-lab-showcase.png)

---

## Quickstart in 60 Seconds

### 1. Try MCP (Python or Node.js)
```bash
export ROBITA_API_KEY="pat_your_key_from_settings"
cd examples/mcp/node && node robita-mcp-client.mjs robita_whoami
```

### 2. Try A2A v1.0 Locally (Zero Dependencies)
```bash
# Terminal 1: Start sample external A2A v1.0 agent
python examples/a2a/server/sample_a2a_agent.py --port 8790

# Terminal 2: Discover Agent Card & send message/send
pip install -r examples/a2a/client/requirements.txt
python examples/a2a/client/robita_a2a_client.py \
  --base-url http://127.0.0.1:8790 \
  --rpc-url http://127.0.0.1:8790/a2a \
  --message "Hello Robita A2A!"
```

### 3. Build & Validate a Custom Plugin in VS Code
```bash
pip install -e ./tools/robita-plugin-sdk
robita-plugin validate ./examples/plugins/acmenova-customer-service
robita-plugin init my-assistant --template rtalk-bot
```

---

## License
MIT — see [LICENSE](./LICENSE).
