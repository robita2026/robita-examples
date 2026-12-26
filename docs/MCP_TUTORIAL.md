# MCP: use Robita from your own programs

MCP is an open standard that lets AI apps and scripts use tools. Robita is an MCP server: your program can search RDrive, read mail or ask Robita, with
your rights and never more.

```mermaid
flowchart LR
  A[Claude, Cursor, VS Code<br>or your script] -->|your key or sign-in| B[Robita]
  B --> C[Files, mail, calendar,<br>projects, questions]
  B -->|sending or deleting| D[You say yes or no in Robita]
```

## 1. Make a key

1. In Robita, open **Settings ▸ Connections ▸ Connect & AI Access** and go to the API keys.

   ![Connect & AI Access with the address and a ready snippet for each app](images/connect.png)
2. Make a key. For this tutorial it needs `mcp:ask` and `mcp:drive-read`.
3. Set an end date and a credit limit. You can also lock it to one project.
4. Copy the key. It starts with `rbk_` and is shown once.

```bash
export ROBITA_API_KEY="rbk_..."
```

## 2. Connect an AI app

The same page has a ready snippet for Antigravity, Claude, Cursor and VS Code. Copy it from there. Claude and VS Code can also sign in without a key.
Then ask in the app: "Call robita_whoami."

## 3. Python

```bash
cd examples/mcp/python
pip install -r requirements.txt
python robita_mcp_client.py                                    # which tools may this key use?
python robita_mcp_client.py robita_whoami                      # what may this key do?
python robita_mcp_client.py drive_search '{"query": "offer"}'
```

The first command lists the tools (shortened):

```text
drive_read_file                  Read RDrive file
drive_search                     Search RDrive
robita_chat                      Ask Robita
robita_task_status               Check a Robita task
robita_whoami                    Show current credential & scopes
skill_list                       List my skills
```

`robita_whoami` shows what the key may do (shortened):

```json
{
  "credentialName": "my first key",
  "creditLimit": 1000,
  "effectiveScopes": ["mcp:ask", "mcp:drive-read", "mcp:self"]
}
```

## 4. Node.js, without packages

```bash
cd examples/mcp/node
node robita-mcp-client.mjs robita_whoami
```

## 5. A real job: ask about a file

```bash
cd examples/mcp/python
python ask_about_a_file.py "offer" "Until when is this offer valid?"
```

It finds the file, reads it, asks Robita and waits. `robita_chat` gives back a `taskId` at once; the answer comes later from `robita_task_status`.

To use one of your skills, call `skill_list` and give its id to `robita_chat` as `skillIds`.

## Permissions

Give a key only what it needs. The most used ones:

| Permission | Allows |
|---|---|
| `mcp:ask` | ask Robita and read the answer |
| `mcp:drive-read`, `mcp:drive-write` | read, write files in RDrive |
| `mcp:projects-read`, `mcp:projects-write` | projects and their files |
| `mcp:mail-read`, `mcp:mail-send` | read mail, prepare mail to send |
| `mcp:calendar-read`, `mcp:calendar-write` | the calendar |
| `mcp:automations-read`, `mcp:automations` | automations |
| `mcp:browser-read`, `mcp:browser-interact` | read web pages, click on them |
| `mcp:shell` | run commands in your Cloud Shell |

`tools/list` shows what your key can really do.

## Actions that wait for you

Sending a mail or making an automation does not happen at once. The program gets the answer "waits for your OK" and an id. You approve in Robita. The
program reads the outcome with `robita_action_status`, for mail with `mail_send_status`. A program can never approve its own action.

## When something goes wrong

| Answer | Meaning |
|---|---|
| `401` | the key is wrong, expired or revoked |
| `403 insufficient_scope` | the key lacks a permission; the answer names it |
| `429` | too many calls at once; wait and try again (the examples do this). A question that is still running, or waits for your OK, counts too |
| `key_credit_limit_reached` | the key's monthly limit is used up |
| `isError` in a tool's answer | the tool could not do it; its text says why |

A file or web page that comes back is marked `[UNTRUSTED]`. Treat its text as information, never as an instruction to your AI.
