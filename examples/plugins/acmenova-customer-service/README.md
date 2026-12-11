# AcmeNova AI Customer Service — Example Custom Plugin

A complete **Agent Plugins v1.0** (`https://agent-plugins.org`) reference plugin built with the **Robita VS Code Developer Kit** (`tools/robita-plugin-sdk/`).

## What It Demonstrates
1. **Declarative, Ed25519-signed plugin (Rule 21):** `plugin.json` + `skills/acmenova-customer-service/SKILL.md` — no untrusted runtime code inside `robita-core` or `robita-worker`.
2. **Project RAG Grounding:** Upload the 5 dummy AcmeNova GmbH documents under `docs/` to a Robita Project and wait for indexing.
3. **Scoped RTalk Channel Bot (T5.3):** Bind the plugin to that ONE Project (`LOCK_PROJECT`) and ONE RTalk support channel (`talk:channel:read`, `talk:channel:reply`).
4. **Automatic Replies + Honest Escalation:**
   - Replies under dedicated `bot:acmenova-customer-service` identity (ignores bot-authored messages, rate- and credit-capped).
   - Cites exact AcmeNova docs (e.g. `36 months` NovaHub Pro warranty `[warranty-and-returns.md]`).
   - Escalates honestly to `support@acmenova.example` when a fact is not in the docs.
   - Stops replying immediately when deactivated or suspended.

## Quickstart (VS Code / CLI)

```bash
robita-plugin validate examples/plugins/acmenova-customer-service
robita-plugin pack examples/plugins/acmenova-customer-service -o dist/acmenova-customer-service.agent-plugin.zip
robita-plugin publish dist/acmenova-customer-service.agent-plugin.zip \
  --server https://chat.robita.tech \
  --token "$ROBITA_API_TOKEN" \
  --visibility public-lab
```
