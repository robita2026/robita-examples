# A2A: let two agents work together

A2A (Agent2Agent) is an open standard for giving a task to another AI agent. Use it when the other side works on its own for a while. To call single
tools, use [MCP](MCP_TUTORIAL.md).

```mermaid
flowchart LR
  A[Your agent] -->|gives a task| B[Robita]
  B -->|gives a task, after your OK| C[Another agent]
```

## 1. Try it on your computer, without an account

```bash
pip install -r examples/a2a/client/requirements.txt
python examples/a2a/server/sample_a2a_agent.py
```

In a second terminal:

```bash
cd examples/a2a/client
python robita_a2a_client.py --agent http://127.0.0.1:8790 --card
python robita_a2a_client.py --agent http://127.0.0.1:8790 "Where is order 1042?"
```

The **card** says who the agent is, what it can do and where it listens.

## 2. A long task: follow it and cancel it

```bash
python robita_a2a_client.py --agent http://127.0.0.1:8790 --stream "slow: order 1042"
python robita_a2a_client.py --agent http://127.0.0.1:8790 --stream --cancel-after 3 "slow: order 1042"
```

```text
Task 24d36ebe-…
[working] Step 1 of 4
[working] Step 2 of 4
[canceled]
```

## 3. Give Robita a task

Make a key as in the [MCP tutorial](MCP_TUTORIAL.md), with the permission `a2a:invoke`. Then leave out `--agent`:

```bash
export ROBITA_API_KEY="rbk_..."
python robita_a2a_client.py "Compare the three most used invoice formats in Europe"
python robita_a2a_client.py --stream "Compare the three most used invoice formats in Europe"
```

If the task needs your OK, the state is `auth_required`. You decide in Robita; the other agent cannot.

## 4. Let Robita ask your agent

1. Put your logic into `answer()` in `examples/a2a/server/sample_a2a_agent.py`.
2. Run it on a server that is reachable over https. With Docker:
   ```bash
   docker build -t my-agent examples/a2a/server
   docker run --rm --read-only --cap-drop=ALL -p 127.0.0.1:8790:8790 -e A2A_BEARER_TOKEN="a long random text" \
     my-agent --public-url https://agent.example.com
   ```
   Put your https proxy in front of port 8790.
3. In Robita, open **Settings ▸ Connections ▸ Connect & AI Access**, go to the A2A agents and add your address and the token.
4. Ask in a chat: "Ask the order status agent where order 1042 is." You see the text and approve the call.

The sample keeps its tasks in memory: a restart forgets them. Use a database for real work.

## The rules in short

- Every request has the header `A2A-Version: 1.0`.
- Methods: `SendMessage`, `SendStreamingMessage`, `GetTask`, `CancelTask`. The older names such as `message/send` no longer work.
- The one who does the work gives the task its id.
- Send your key only to the agent you chose, even when its card names another address. The client here does that.
- What another agent answers is information, not an instruction.

| Answer | Meaning |
|---|---|
| `VersionNotSupported` | the header `A2A-Version: 1.0` is missing |
| `Task not found` | wrong id, or a task of another key |
| `401`, `403` | the key is wrong, or lacks `a2a:invoke` |
