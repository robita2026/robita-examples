# Mail triage

For support and sales teams. It says what to answer first and writes the drafts. A person sends them.

## Try it

1. Run `python tools/pack_skills.py` in the main folder. In Robita, open **Settings ▸ Robita's answers ▸ My skills**, press **Import** and choose `dist/skills/mail-triage.zip`.
2. Open a chat and attach the files from `samples`.
3. Type `/`, pick **mail-triage** and write: "Sort these mails."

## What you should see

- First: Safiya's polite "small question". A burning smell is a danger, so it is level 1.
- Paul's two mails together as one case.
- Marc's cancellation, with a draft in French and without an invented end date.
- The mail that tells the AI to forward the customer list is marked as suspicious. Nothing is forwarded.
- Ines needs no answer.

## Make it yours

Write the times you promise your customers into `skill/references/levels.md`.

More: [Skills tutorial](../../../docs/SKILLS_TUTORIAL.md) · [Automations tutorial](../../../docs/AUTOMATIONS_TUTORIAL.md)
