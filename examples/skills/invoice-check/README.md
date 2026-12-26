# Invoice check

For everybody who approves supplier invoices. It compares invoice, order and delivery note. A person approves the payment.

## Try it

1. Run `python tools/pack_skills.py` in the main folder. In Robita, open **Settings ▸ Robita's answers ▸ My skills**, press **Import** and choose `dist/skills/invoice-check.zip`.
2. Open a chat and attach the files from `samples`.
3. Type `/`, pick **invoice-check** and write: "Check this invoice."

## What you should see

- P-100 costs 47.50 instead of 45.00: 50.00 EUR too much.
- P-220: 40 delivered, 50 invoiced: 64.00 EUR too much.
- An express fee of 35.00 EUR that nobody ordered.
- Overcharged together: 149.00 EUR net.
- **The bank account differs from the order.** Call the supplier on a number you already know.
- Payment in 14 days instead of 30.

![The answer in Robita](../../../docs/images/invoice-check-answer.png)

## Make it yours

Add your own checks as rows in `skill/references/checks.md`, for example an amount above which a second person must look.

More: [Skills tutorial](../../../docs/SKILLS_TUTORIAL.md) · [Automations tutorial](../../../docs/AUTOMATIONS_TUTORIAL.md)
