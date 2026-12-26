# Automations: let the job run by itself

An automation has three parts: **when** it starts, what Robita **reads and thinks**, and **where the result goes**.
Together with a [skill](SKILLS_TUTORIAL.md) you get the same good result every time.

Cases 1 and 2 read mail, so you need a Robita mailbox (**RMail**). Automations use credits like a chat. Start with one, look at the result for a week, then add the next.

## Case 1: the weekly report, every Monday

1. Import the skill `weekly-report`.
2. Open **Automations** and press **New automation**.
3. In **Describe with AI or refine existing steps**, write:
   ```text
   Every Monday at 07:30, write the weekly report for the last seven days from the mails
   in my mailbox with "status" in the subject. Save it as a note in RDrive and send it to me by mail.
   ```
4. Press **Update draft with AI** and check the three parts.
   **Look at the first part.** The form cannot show a single weekday yet and turns "every Monday" into "every day". Until that is fixed, leave this automation switched off and press **Run now** each Monday.
5. In the AI step, choose the skill `weekly-report`.
6. Press **Save automation**, then **Run now** under **My Recipes**. Nothing starts by itself yet.
7. Would a daily report suit you too? Then you can switch it on now.

The automation reads the 50 newest mails in your inbox, also those you have already opened, and sees how each one begins (the first 1,000 characters). Ask your team to put the news at the top.

## Case 2: urgent customer mails reach you at once

1. Import the skill `mail-triage` and write your own response times into `references/levels.md`.
2. **New automation**, with this text:
   ```text
   When a new mail arrives in RMail, find out how urgent it is and what the customer wants, and draft a reply.
   Add a task for me only when it is urgent.
   ```
   ![Robita turned the text into an automation that starts with each new mail](images/automation-urgent-mail.png)
3. In the AI step, choose the skill `mail-triage`.
4. Under **3. DELIVER**, open **Add to My Tasks**, set **Run** to **Only when urgent** and write under **What counts as urgent?**:
   `level 1, danger to people, a site is down, a legal deadline within 2 days`
5. Use **Sender contains** or **Subject contains** if only some mails matter. Each mail that starts the automation costs credits.

The reply is a draft in the result. You send it yourself.

## Case 3: tell me only when something changes

This one needs no skill. In a chat, write:

```text
Every weekday at 8, check these three supplier pages and tell me only when a price changed: …
```

Robita makes a **watch**. It stays quiet when nothing changed.

## Good to know

- **Your OK:** a step that writes to your mailbox or calendar waits. You see **Approval required** on the Automations page.
- **Only to you:** the mail summary goes to your own address, never to others.
- **Stop:** the switch in **My Recipes**, or **Pause all automations** for everything.
- **Share:** **Share as installable blueprint** gives colleagues a copy that uses their own mailbox and credits.
- **It failed?** Open the recipe and read **Recent runs**.

## More ideas

| Job | Starts | Skill |
|---|---|---|
| Check supplier invoices | new mail with an attachment, subject contains "invoice" | `invoice-check` |
| Contracts that end soon | on the 1st of each month | `contract-check` |
| Tasks from meeting notes | new mail, subject contains "minutes" | `meeting-to-tasks` |
