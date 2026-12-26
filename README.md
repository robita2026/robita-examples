<p align="center"><img src="docs/images/banner.png" alt="Robita examples: skills, automations, MCP, A2A and plugins"></p>

<p align="center">
  <a href="docs/MCP_TUTORIAL.md"><img src="https://img.shields.io/badge/MCP-2026--07--28-1d63d6" alt="MCP 2026-07-28"></a>
  <a href="docs/A2A_TUTORIAL.md"><img src="https://img.shields.io/badge/A2A-1.0-1d63d6" alt="A2A 1.0"></a>
  <a href="docs/PLUGIN_DEVELOPMENT.md"><img src="https://img.shields.io/badge/Agent_Plugins-1.1.0-1d63d6" alt="Agent Plugins 1.1.0"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-2ea44f" alt="MIT licence"></a>
</p>

# Robita examples

Working examples for [Robita](https://robita.tech): teach it your way of working, connect your own programs, and build plugins.
All companies, people and numbers in the samples are made up.

## Where do I start?

| I want to … | Start here | Programming? |
|---|---|---|
| have Robita do a job my way, every time | [Skills](docs/SKILLS_TUTORIAL.md) | no |
| have that job run by itself | [Automations](docs/AUTOMATIONS_TUTORIAL.md) | no |
| have a helper answer questions in a channel | [Channel helper](docs/CHANNEL_HELPER_TUTORIAL.md) | no |
| use Robita from Claude, Cursor, VS Code or a script | [MCP](docs/MCP_TUTORIAL.md) | a little |
| let two AI agents work together | [A2A](docs/A2A_TUTORIAL.md) | yes |
| share skills, tools and rules with others | [Plugins](docs/PLUGIN_DEVELOPMENT.md) | a little |

New here? Take a skill. It is one text file and takes five minutes.

## What it looks like

Attach an invoice, the order and the delivery note, pick the skill `invoice-check`, and write "Check this invoice."
This is the real answer to the [sample files](examples/skills/invoice-check/samples):

![Robita lists three overcharged lines, 149.00 EUR together, and warns that the bank account differs from the order](docs/images/invoice-check-answer.png)

## What do I need?

| To use … | You need |
|---|---|
| skills, automations, channel helpers, plugins | a Robita account, [free to start](https://robita.tech) |
| the MCP and A2A programs with Robita | an account and an API key you make yourself |
| the sample agent, the mail guard and all checks | nothing, they run on your computer |

## Business skills, ready to import

| Skill | What it does |
|---|---|
| [weekly-report](examples/skills/weekly-report) | one page for the manager, from notes and numbers |
| [invoice-check](examples/skills/invoice-check) | compares invoice, order and delivery, and lists each difference |
| [mail-triage](examples/skills/mail-triage) | sorts customer mails by urgency and drafts the replies |
| [contract-check](examples/skills/contract-check) | deadlines, costs and unusual clauses, each with its clause number |
| [meeting-to-tasks](examples/skills/meeting-to-tasks) | decisions, tasks with owner and date, open questions |

Each folder has the skill, sample files to try it with, and the result to expect.

## Code

| Folder | Content |
|---|---|
| [examples/mcp](examples/mcp) | Python and Node.js clients; ask Robita about a file in RDrive |
| [examples/a2a](examples/a2a) | a client that follows and cancels long tasks; an agent that Robita can ask |
| [examples/plugins](examples/plugins) | customer service, mail guard (a hook), stock levels (your own tool server) |
| [tools/robita-plugin-sdk](tools/robita-plugin-sdk) | `robita-plugin`: create, check and pack a plugin |

## Try it without an account

```bash
pip install -r examples/a2a/client/requirements.txt
python examples/a2a/server/sample_a2a_agent.py        # first terminal
python examples/a2a/client/robita_a2a_client.py --agent http://127.0.0.1:8790 --stream "slow: order 1042"
```

```text
Task a6eea09d-…
[working] Step 1 of 4
[working] Step 2 of 4
[working] Step 3 of 4
[working] Step 4 of 4
Order 1042: shipped, arrives on Friday.
[completed]
```

## Keep your key safe

An API key acts as you. Keep it in an environment variable, never in a file you share. Give it only the permissions it needs,
an end date and a credit limit. If it gets out, revoke it in Robita under **Settings ▸ Connections ▸ Connect & AI Access**.

## Versions

Agent Plugins 1.1.0, A2A 1.0, MCP 2026-07-28. Python 3.10 or newer (3.11 for `robita-plugin`), Node.js 20 or newer.
Check everything in this repository with `python -m unittest discover -s tests`.

[MIT licence](LICENSE)
