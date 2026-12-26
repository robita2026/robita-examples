# Plugins: share skills, tools and rules

A plugin is a folder in the open format [Agent Plugins 1.1.0](https://agent-plugins.org/specification). You upload it as a ZIP in the Robita Markt.

| Part | Use it to | Example |
|---|---|---|
| `skills/` | give Robita a way of working | [acmenova-customer-service](../examples/plugins/acmenova-customer-service) |
| `hooks.json` | check each action before it happens | [mail-guard](../examples/plugins/mail-guard) |
| `mcp.json` | connect your own tool server | [mcp-docker-starter](../examples/plugins/mcp-docker-starter) |

Only want one skill for yourself? You do not need a plugin, see [Skills](SKILLS_TUTORIAL.md).

## 1. Make one

```bash
pip install -e tools/robita-plugin-sdk
robita-plugin init my-helper                           # one skill
robita-plugin init my-guard --template hooks           # with a hook
robita-plugin init my-tools --template mcp-docker      # with a tool server
```

## 2. The folder

```text
my-helper/
├── plugin.json              name, version, texts for the store, permissions
├── skills/my-helper-skill/
│   └── SKILL.md             plus references/, assets/ or scripts/
├── hooks.json               optional
└── mcp.json                 optional
```

- Each JSON file names version 1.1.0 in `$schema`.
- Under `extensions["tech.robita"]` in `plugin.json`: the store texts in English, German, French and Arabic, and the permissions people read before they install.
- At most 200 files and 10 MB.

## 3. A hook: stop an action before it happens

`mail-guard` stops mail to addresses outside your company. Robita runs the small program before each action and gives it the action as JSON:

```json
{"tool_name": "mail_send", "tool_input": {"to": ["lena@other.example"], "subject": "Offer"}}
```

The program prints nothing when it has no objection, or:

```json
{"decision": "deny", "reason": "Mail guard: not on the list of allowed companies: lena@other.example."}
```

Try it without Robita:

```bash
echo '{"tool_name": "mail_send", "tool_input": {"to": ["lena@other.example"]}}' | python examples/plugins/mail-guard/hooks/mail_guard.py
```

- A hook can say no. It can never say yes: Robita still asks where it always asks.
- It has 10 seconds, no internet and no passwords.
- **A hook that crashes counts as "no objection".** So catch errors and deny, as `mail_guard.py` does.
- The moments: `SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop`.

## 4. Your own tool server

`mcp-docker-starter` answers questions about stock. The server runs on **your** machine, not in Robita.

```bash
cd examples/plugins/mcp-docker-starter
docker build -f docker/Dockerfile -t stock-levels docker/
docker run --rm --read-only --cap-drop=ALL --security-opt=no-new-privileges:true -p 127.0.0.1:8787:8787 stock-levels
```

Put it behind https, write that address into `mcp.json`, and the same host into `externalHosts` in `plugin.json`. The file `mcp.json` is public: never put a
key there. Each person enters their own key after the install. Servers of the kinds `stdio` and `sse` are skipped.

## 5. Check, pack, upload

```bash
robita-plugin validate ./my-helper
robita-plugin pack ./my-helper -o my-helper.agent-plugin.zip
```

```text
OK: ./my-helper is a valid Agent Plugins 1.1.0 Robita bundle.
```

Then in the **Robita Markt**, tab **My Markt**: **Choose plugin ZIP**, choose the visibility, **Verify & upload**.

| Visibility | Who can install it | Who approves it |
|---|---|---|
| Private | you | nobody, it is ready at once |
| Organization | your company | your company's admin |
| Public Lab | everyone | Robita |

For an update, raise `version` in `plugin.json` and upload again. People decide themselves when to update.
