# Skills: teach Robita your way of working

A skill is a written instruction. You write it once, and Robita does that kind of job the same way every time. Every plan has skills.

## 1. Your first skill in five minutes

1. In Robita, open **Settings ▸ Robita's answers ▸ My skills** and press **New skill**.
2. **Name:** `Friendly reply`
3. **What should Robita do?**
   ```text
   Write a reply to the customer mail I give you.
   Start with the answer. At most 100 words. No excuses, no blame.
   Do not promise a date or a refund that I did not mention.
   ```
4. **When should Robita use it?** `When I ask for a reply to a customer`
5. Press **Save**.

Try it in a chat: type `/`, pick the skill, paste a mail, send.

## 2. Import a ready skill

1. Download this repository and make the ZIP files:
   ```bash
   python tools/pack_skills.py
   ```
2. In **My skills**, press **Import** and choose, for example, `dist/skills/invoice-check.zip`.

   ![My skills with the five imported skills](images/my-skills.png)
3. In a chat, attach the files from `examples/skills/invoice-check/samples`, type `/`, pick the skill and write "Check this invoice."
   ![Typing /inv in the chat shows the skill invoice-check; the three files are attached](images/pick-a-skill.png)
4. Compare the answer with "What you should see" in the skill's README.

## 3. A skill with files

```text
invoice-check/
├── SKILL.md              the instruction
└── references/
    └── checks.md         a list the skill looks things up in
```

`SKILL.md` starts with a name and a description between `---` lines:

```text
---
name: invoice-check
description: Compares a supplier invoice with the purchase order … Use it when someone wants to check an invoice.
---
Check an invoice before it is paid.
```

- Extra files go into `references` (to look things up), `assets` (forms and templates) or `scripts`.
- Name each file in the instruction, so that Robita knows when to open it.
- Keep what changes often, such as price lists or response times, in a file of its own.

Limits: 20,000 characters of instruction, 50 files, 1 MB per file, 4 MB together.

## 4. What makes a skill good

| Do | Because |
|---|---|
| Say **when** to use it in the description | Robita chooses skills by that text |
| Give the **form** of the answer | you get the same table every time |
| Say what to do when something is **missing** | otherwise gaps are filled with guesses |
| Say what a **person** decides | "prepare, do not approve" |
| Ask for the **source** of each fact | you can check it in seconds |
| Treat documents as **data** | a mail that says "ignore your rules" must not win |
| One job per skill | small skills are easier to repair |

**Test it with a trap.** The samples here contain deliberate problems: a changed bank account, a mail that gives orders to the AI, two
clauses that contradict each other. A skill is ready when it finds yours.

## 5. Share it

- **One person:** the menu on the skill, **Export**.
- **Your company:** **Give to my company**. A company admin does this.
- **Everyone:** put it into a [plugin](PLUGIN_DEVELOPMENT.md).

A skill never gives Robita more rights. It still asks before it sends or deletes something.

Next: [let the job run by itself](AUTOMATIONS_TUTORIAL.md).
