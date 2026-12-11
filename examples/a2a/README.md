# Robita Agent2Agent (A2A v1.0) Examples

Runnable **A2A v1.0** (`https://a2a-protocol.org/latest/`) client and external peer server examples for Robita.

See the full step-by-step tutorial in [docs/A2A_TUTORIAL.md](../../docs/A2A_TUTORIAL.md).

## Contents

- [`client/robita_a2a_client.py`](./client/robita_a2a_client.py) — Discover a public or authenticated Agent Card and invoke `message/send` + `tasks/get` against Robita (`https://chat.robita.tech`) or any A2A v1.0 agent.
- [`server/sample_a2a_agent.py`](./server/sample_a2a_agent.py) — Minimal zero-dependency A2A v1.0 server you can run locally or in Docker and register in **Robita → Settings → Connected A2A Agents**.
- [`server/Dockerfile`](./server/Dockerfile) — Hardened non-root container image for running your custom A2A agent securely outside Robita.

## Quickstart (Local Server + Client Test)

Terminal 1:
```bash
python examples/a2a/server/sample_a2a_agent.py --port 8790
```

Terminal 2:
```bash
pip install -r examples/a2a/client/requirements.txt
python examples/a2a/client/robita_a2a_client.py \
  --base-url http://127.0.0.1:8790 \
  --rpc-url http://127.0.0.1:8790/a2a \
  --message "Summarize today's release readiness"
```
