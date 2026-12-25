# Mail guard: a hook

Stops Robita from sending mail to addresses outside your company. The check runs before each mail, whatever the AI was told.

1. Write your domains into `hooks/allowed-domains.txt`, one per line.
2. Try it:
   ```bash
   echo '{"tool_name": "mail_send", "tool_input": {"to": ["lena@other.example"]}}' | python hooks/mail_guard.py
   ```
3. Pack and upload it: [Plugins](../../../docs/PLUGIN_DEVELOPMENT.md).

**Limits.** It checks mail that Robita sends. It does not check calendar invitations, shared files, chat messages or mail that you send yourself. Replies
are stopped, because a hook does not see who gets them. A hook that cannot start counts as "no objection", so it is an extra safety net and does not
replace your company's rules in Robita.
