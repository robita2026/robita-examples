# Robita Custom Plugin Development Guide (VS Code Kit & Rule 21)

![Robita Custom Plugin Security Model](./images/plugin-security-model.svg)

Build, validate, pack, and publish **Agent Plugins v1.0** (`https://agent-plugins.org`) for **Robita Markt** and **Robita.Tech Lab** directly from VS Code.

> Source repository: [`https://github.com/robita2026/robita-examples`](https://github.com/robita2026/robita-examples)

---

## 1. Security Model (Golden Rule 21)

Robita strictly separates **declarative plugins** from **custom executable code**:

| Plugin Type | Where It Runs | Verification & Trust |
|---|---|---|
| **Declarative Plugin** (`plugin.json` + `skills/*/SKILL.md` + RTalk bot triggers + optional sealed HTML UI) | Hosted and executed inside Robita Markt | Verified by `package_verifier.py` (strict `./` paths, zero symlinks, ClamAV, sealed `connect-src 'none'` HTML CSP, permission diff) and **Ed25519-signed** before activation. |
| **Custom Code Plugin** (Remote MCP / A2A server) | Runs as a **hardened non-root Docker container** on **your own host** or a physically isolated Plugin Runner — **never** inside `robita-core`, `robita-worker`, or `robita-net` | `mcp.json` must use HTTPS `streamable-http` (local `stdio` is rejected). Endpoints are SSRF-checked against private/loopback/metadata IPs. |

---

## 2. Quickstart with the VS Code Developer Kit

Install the local CLI from `tools/robita-plugin-sdk/`:

```bash
pip install -e tools/robita-plugin-sdk
```

Scaffold a new plugin:

```bash
# Declarative skill plugin
robita-plugin init my-helper --template declarative

# Scoped RTalk channel bot bound to a Project's RAG
robita-plugin init acmenova-customer-service --template rtalk-bot

# Sealed HTML UI plugin (connect-src 'none')
robita-plugin init my-dashboard --template html-ui

# Remote MCP server with hardened non-root Dockerfile
robita-plugin init my-erp-connector --template mcp-docker
```

Open the generated folder in **VS Code**. Every scaffold includes:
- `.vscode/tasks.json` — one-click **Validate**, **Pack ZIP**, **Build Hardened MCP Docker Image**, and **Publish to My Markt** tasks (`Ctrl+Shift+B` / `Tasks: Run Task`).
- `.vscode/launch.json` — debugger profiles for local validation and remote MCP server debugging.

---

## 3. Package Layout (`agent-plugins.org` v1.0)

```text
my-plugin/
├── plugin.json                        # Agent Plugins v1.0 manifest + extensions["tech.robita"]
├── mcp.json                           # Optional: remote HTTPS streamable-http MCP servers (no stdio)
├── skills/
│   └── my-skill/
│       └── SKILL.md                   # YAML frontmatter + Markdown instructions
└── tech.robita/
    └── ui/
        └── index.html                 # Optional: self-contained HTML UI (connect-src 'none')
```

### Manifest (`plugin.json`)

- `$schema` must be `"https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"`.
- `extensions["tech.robita"]` holds 4-language storefront copy (`en`, `de`, `fr`, `ar` — plain text, no HTML), human-readable `permissions` (`reads`, `writes`, `externalHosts`, `approvalRequired`), and optional `rtalkBot` channel trigger metadata.

### Sealed HTML UI Rules

HTML/JS/CSS assets inside `tech.robita/ui/` are served with `connect-src 'none'` and statically verified before signing:
- No external `<script src="https://...">`, `<link>`, `<iframe>`, or `<img>` URLs.
- No `fetch()`, `XMLHttpRequest`, `WebSocket`, `EventSource`, or `navigator.sendBeacon()`.
- No `window.parent`, `window.top`, `document.cookie`, `localStorage`, or `sessionStorage`.
- SVGs must not contain `<script>` or inline `on*=` handlers.

---

## 4. Validate, Pack & Publish

```bash
# 1. Local Rule 21 validation
robita-plugin validate ./my-plugin

# 2. Deterministic ZIP bundle (excludes .git, .vscode, docker/)
robita-plugin pack ./my-plugin -o dist/my-plugin.agent-plugin.zip

# 3. Upload to My Markt (private = auto-signed immediately for your account)
robita-plugin publish ./my-plugin \
  --server https://chat.robita.tech \
  --token "$ROBITA_API_TOKEN" \
  --visibility private
```

### Visibility & Review Lifecycle

1. **`private`** — automatically Ed25519-signed upon passing all verifier checks so you can test immediately.
2. **`org`** — enters organization review; an Enterprise admin approves & signs at `/api/v1/org/markt/submissions`.
3. **`public-lab`** — enters Robita platform security review; once approved & Ed25519-signed at `/api/v1/platform/admin/markt/submissions`, the listing appears in **Robita Markt** and on **`https://robita.tech/lab`** with its permissions summary and badge.

You can also upload, inspect check reports, view signed version history, submit for Lab review, or withdraw directly in **Robita Markt → My Markt**.

---

## 5. Running a Remote MCP Server (Hardened Docker)

For custom backend code (`--template mcp-docker`), build and run the non-root container on your own infrastructure:

```bash
docker build -f docker/Dockerfile -t my-mcp:1.0.0 docker/
docker run --rm \
  --read-only \
  --cap-drop=ALL \
  --security-opt=no-new-privileges:true \
  --pids-limit=64 \
  --memory=256m \
  -p 8787:8787 \
  my-mcp:1.0.0
```

Expose it behind TLS (`https://mcp.yourdomain.com/mcp`) and reference that public HTTPS URL in `mcp.json`.

---

## 6. Tips & Troubleshooting

- **Always run `robita-plugin validate .` before packing or publishing.** It catches forbidden symlinks, invalid slugs, `stdio` servers in `mcp.json`, and HTML sandbox violations in seconds.
- **Test in `private` visibility first:** Publishing with `--visibility private` runs the full server-side scanner and immediately signs your bundle with Ed25519 so only your account can install and test it before submitting to `org` or `public-lab`.
- **Keep `.vscode/` and secrets out of ZIPs:** `robita-plugin pack` automatically excludes `.vscode/`, `docker/`, `.git/`, and `.env` so your ZIP stays small and clean.

| Verifier Error Code | Meaning | Fix |
|---|---|---|
| `stdio_not_allowed` | `mcp.json` uses `"type": "stdio"` | Replace with a remote `"type": "streamable-http"` `https://...` URL. |
| `external_script_forbidden` | `<script src="https://...">` in `tech.robita/ui/` | Inline your JS/CSS inside your sealed HTML bundle (`connect-src 'none'`). |
| `network_api_forbidden` | `fetch()`, `XMLHttpRequest`, or `WebSocket` in UI | Sealed HTML UIs cannot call the network directly; expose tools/data via plugin skills or remote MCP. |
| `sandbox_escape_forbidden` | `localStorage`, `sessionStorage`, `document.cookie`, or `window.parent` | Remove frame/storage access from UI scripts. |
