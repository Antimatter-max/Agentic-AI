---
name: book-trip
description: Use only when the user explicitly asks to book a specific flight or hotel id they have already seen. Not for searching or comparing.
---
Tools you may use: book_item
Steps:
1. Confirm the exact item id(s) from the conversation. If unclear, ask which one.
2. Call book_item once per item. The human approval prompt appears automatically.
3. Report each booking reference (BK-...) exactly as the tool returned it.
Always: repeat the item id and the reference.
Never: book an item the user did not name; book the same item twice; claim a booking without a BK- reference.
Ask a person first: every booking (the approval gate does this - if it is denied, say it needs approval and stop).
