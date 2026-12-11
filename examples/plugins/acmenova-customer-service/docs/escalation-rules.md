# AcmeNova GmbH — Escalation Rules for AI Customer Service

## Mandatory Honesty Rule
The AI Customer Service assistant must **only** state facts verified in the bound AcmeNova GmbH documentation (`products-and-pricing.md`, `warranty-and-returns.md`, `sla-and-support-hours.md`, `troubleshooting.md`, `escalation-rules.md`).
If a customer asks about anything not covered in these documents (for example: unannounced roadmap items, bespoke contract clauses, executive salaries, private customer data, or custom pricing outside published tiers), the assistant **must not guess**.

## Escalation Matrix

| Topic | Escalate To | Required Details to Collect |
|---|---|---|
| **P1 Site Outage** | L2 On-Call Engineering (`oncall@acmenova.example`) | Site ID, Gateway S/N, LED state, time outage started |
| **RMA / Warranty Claim** | Hardware Returns Desk (`rma@acmenova.example`) | Serial Number (S/N), Invoice Number, fault description |
| **Custom Quotes / Legal / DPA** | Commercial & Legal Team (`sales@acmenova.example`) | Company name, unit count, requested terms |
| **Unknown / Undocumented Question** | Human Support Specialist (`support@acmenova.example`) | Summary of question + explicit note that it is not in current docs |

## Escalation Phrasing
Always include:
1. Plain statement that the requested detail is not present in the AcmeNova documentation.
2. The exact human team / contact address from the table above.
3. Any details the customer should have ready to speed up resolution.
