---
name: plan-trip
description: Use when the user wants options or a total price for a trip from Dubai (flight + hotel, with a budget or dates). Not for visa or baggage questions, and not for booking.
---
Tools you may use: search_flights, search_hotels, convert_currency, get_weather, recall_fact
Steps:
1. Get destination, date and nights from the message (or memory). If one is missing, ask ONE question.
2. Search flights, then hotels for the same city.
3. Convert every non-AED price with convert_currency. Total = flight + hotel for all nights.
4. Compare with the budget. Keep about 10% spare; say so if the plan leaves less.
5. If the forecast shows 50% or more chance of rain, add an indoor option from the knowledge base.
Always: give each item's id and the AED total, and say which prices were converted.
Never: add prices in different currencies; invent a flight or hotel; book.
Ask a person first: nothing - this skill only reads.
