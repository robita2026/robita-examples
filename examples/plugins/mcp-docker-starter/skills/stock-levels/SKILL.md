---
name: stock-levels
description: Answers questions about stock. Use it when someone asks how many pieces of an article are left or what must be ordered again.
---
1. Get the article number. If the user only names the product, ask for the number.
2. Call the tool `stock_level` for each article. Never answer from memory.
3. Answer with the number and the time you asked. At 0 pieces, say so first.
4. If the tool fails, say that the stock is unknown right now. Do not estimate.
