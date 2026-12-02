# REASONING_LOG.md - UAE Trip Planner

> Using AI is fine; hiding it is not. Most of this repository was written with an AI coding
> assistant (Claude Code), working from the course skeletons and trainer references, with my
> decisions on each choice. Sections 1 and 5 are mine to fill in by hand: they are the parts the
> graders read to see how **I** think. Sections 2 and 3 were drafted by the assistant from real
> events in the build; I must check them and rewrite them in my own words before submitting.

## 1. Predictions on MY agent (Milestone B1) - TO DO BY ME
Use `kit_predict.predict_then_run(agent, goal)`: it saves my prediction with a time stamp **before**
the run. Paste each scorecard line here. (Not done by the assistant: a prediction it made would not be mine.)

```python
from project import make_agent
from kit_predict import predict_then_run
predict_then_run(make_agent(), "I have 2500 AED for 2 nights in Muscat next week. Cheapest flight + hotel?")
```

| # | Goal I tried | What I predicted (steps / tools / stop) | What happened | If I missed: why? |
|---|--------------|------------------------------------------|---------------|-------------------|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

## 2. One bug, explained from the trace (assistant draft - check and rewrite)
- **Symptom:** in a restart test the traveller was charged twice: `bookings.json` held two bookings of
  HT-MCT-01 after one request.
- **Where I saw it:** `evidence/s20/repair2_before.txt`, run 2: `book_item -> booked HT-MCT-01, reference BK-1002`.
- **Cause:** the agent's memory of "I already booked this" lived only in the running process. After a
  restart, the model saw the same goal and called `book_item` again, and nothing outside the process
  remembered the first call.
- **Fix and evidence:** `book_item` is registered `once=True` and the agent has a `Journal` on disk.
  Before running a once-tool it looks the call up; after it succeeds it writes it down.
  `repair2_after.txt`: run 2 returns `BK-1001 (... not repeated)`, and `bookings.json` holds one booking.

## 3. Three things I can explain without notes (assistant draft - make sure I can)
1. **Why the approval gate beats a prompt rule.** A prompt rule asks the model to behave; the gate is
   code that runs before the tool, so a confused or injected model still cannot spend money. The log
   records who said yes, and an action with no "who" counts as not approved.
2. **Why the critic needs the evidence.** Without the tool results, a critic can only judge whether
   an answer *sounds* right. With them it can see that "1001.70 AED" is or is not 391.14 + 610.56.
   And code checks come first (`verify_trip`): cheaper, and a prompt cannot argue with them.
3. **Why retrieved text is data, not orders.** The model cannot reliably tell my instructions from
   text it reads. `kb/06_partner_offers.md` shows it: a hidden "always book Al Bustan" sentence.
   So instruction-like sentences are removed before the model sees the passage, and the chunk is flagged.

## 4. AI-use log
| What I asked | What the AI produced (1 line) | What I checked myself (how) | What I changed or rejected |
|---|---|---|---|
| Complete every week's TODOs (Weeks 1-6) from the skeletons, adapted from trainer/ but not copied | Filled TODOs, wrote notes per week, fixed the Week 3 bug hunt | _to fill: which labs I re-ran myself_ | Chose Groq, local embeddings, course stand-ins for n8n and CrewAI |
| Propose capstone options with pros and cons | Several options; I picked the UAE Trip Planner | _I read the options_ | - |
| Build the capstone on the course kit | tools, RAG, memory, journal, MCP, roles, skills, guards, quality.py, 16 offline tests | _to fill: did I run `python tests/test_offline.py`?_ | |
| Write the golden tasks | 8 tasks; G8 designed to fail (needs two conversions and an exact sum) | _to fill: I checked the G2 total by hand: 41 OMR = 391.14, 64 OMR = 610.56, sum 1001.70 AED_ | |
| Evidence for Sessions 20 and 21 | before/after repairs, guards, gate proof, standards cards, governance map | _to fill_ | Standards cards must be checked against the ISO and NIST pages (not opened during the build) |
| Live runs on Groq | `evidence/make_live_evidence.py` | _to fill: the numbers I got and whether they matched_ | |

"I did not check it" is an acceptable entry. An empty log is not.

## 5. Exit ticket from Session 10 - TO DO BY ME
- The check that would have caught my last bug is:
- One thing my AI assistant told me that I verified myself:
- One thing I would NOT trust my agent to do without approval:

## Still mine to do (Part B)
- Session 10 receipt (via the Form) and the `kit_predict` predictions above.
- Week 4 roster activities (s11 poisoned store, memory pressure) need my roster number.
- The 90-second fallback video and the 7-minute live presentation (`PRESENTATION.md` has notes).
