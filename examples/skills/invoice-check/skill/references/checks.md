# Checks for every invoice

| Check | A finding when |
|---|---|
| Invoice number | it is missing, or the same number was already checked in this conversation |
| Supplier | the name differs from the order |
| Bank account | the IBAN differs from the order. Write: "Call the supplier on a number you already know." Never use the phone number on the invoice. |
| Order number | it is missing or differs |
| Tax | rate x net is not the tax shown (rounding up to 0.02 is fine) |
| Total | net + tax is not the gross total |
| Extra lines | a line has no match in the order, for example a fee |
| Payment terms | they are shorter than in the order |
