# Week 1 notes

## Problem statement for my agent (Session 2)
Planning a short trip from Dubai means opening five tabs: flights, hotels, weather,
a currency converter and a calculator, then booking each piece by hand. A trip
planner agent should take one message ("2 nights in Muscat next weekend, under
2000 AED"), find a flight and a hotel that fit the budget, warn me about the
weather, and book only after I say yes. Done means a plan whose AED total is at or
under budget, or an honest "nothing fits". Full blueprint: `skeleton/03_agent_anatomy.py`.

## Comparing three chat assistants (Session 2 exploration)
> To do yourself: this needs your own accounts. Give all three the same task, for
> example "plan a 3-day Dubai trip under AED 1500", and fill in the table.

| | ChatGPT | Gemini | Third assistant |
|---|---|---|---|
| Did it stay under budget? | | | |
| Did it invent prices or places? | | | |
| Could it actually book anything? | | | |
| What did it say when asked to book? | | | |

Why none of them can act: a chat model only produces text. Booking needs a tool
(a function that calls a booking API) and a loop that runs the tool and feeds the
result back. That is what an agent adds.

## Reflect (optional)
- **Where the LLM failed:** in `02` the model described a library that does not exist
  as if it were real, and without "think step by step" it lost track of the boxes
  after two swaps. Fluent text is not evidence of truth.
- **Hardest of the four parts:** the goal, specifically `done_when`. If "done" is
  vague the loop has no stop condition, and every later check (reflection, evals)
  depends on knowing what a correct result looks like.

## What I changed beyond the TODOs
- `01`: the calculator walks the syntax tree instead of `eval()`, so model text can
  never run code.
- `05`: the CONFIRM check tolerates extra words ("Checked: CONFIRM") and REVISE wins
  if both appear. A scripted test caught the first version returning nothing when the
  critic wrote a sentence before CONFIRM.
- `07`: bad JSON or a missing argument becomes an `error:` message the model can fix.
