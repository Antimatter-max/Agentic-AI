# Data governance map - UAE Trip Planner (Session 21)

| Data item | Sensitive | Read by | Write? (who approves) | Kept | Gate before use |
|---|---|---|---|---|---|
| Traveller's request text | personal (may hold names, dates, card numbers) | input guard, then the agent | no | this run (and in the trace) | `check_input`: card and passport numbers redacted, injection and scope checked |
| Travel preferences (`memory.json`) | personal | agent via `recall_fact`, scoped to one user | yes, `remember_fact` (the traveller states it) | **90 days** (`FACT_DAYS`), `forget_fact` deletes and scrubs recent turns | write and read guard: scope, expiry, sensitive values, injected orders |
| Recent turns (`ConversationMemory`) | personal | agent (system prompt) | yes, after each turn | last 8 turns, this session only | forget scrubs them; input already redacted |
| Knowledge base (`kb/*.md`, `index/`) | public | researcher role, `search_travel_policy` | no (edited by me in git) | until changed; index rebuilt when kb changes | `rag.sanitize` strips instruction-like text; MIN_SCORE -> "I don't know" |
| Flight / hotel results | internal | planner role | no | this run | treated as data, never instructions |
| Bookings (`bookings.json`) | personal + money | booker role | **yes, only with a human yes** | until the trip | approval gate, booker fenced to hand-off ids, journal (once per job), kill switch |
| Journal (`journal.json`) | internal | agent | yes, after a booking succeeds | until `finish_job()` clears it | only `once=True` tools are journaled |
| Approval and guard logs | internal (names who approved) | me, the owner | yes, by the agent | printed per session | no keys or card numbers (output guard) |
| Traces (`trace.json`, LangSmith) | personal (request text, answers) | me; LangSmith if enabled | yes | local file overwritten each run; LangSmith per its retention | no user name or id is attached to runs; input redacted before the run |
| Model API (Groq) | personal (prompt, tool results) leaves my machine | Groq | no | per Groq's policy | input redacted first; no card or passport number reaches it |
| API keys (`.env`) | secret | `utils/llm_client.py` only | no | local only, never committed | `.gitignore`; output guard blocks `gsk_` / `sk-` / `lsv2_` keys |

## Where the most sensitive data leaves my system
The **model API**: every prompt goes to Groq, and with LangSmith on, every trace too. That is why the
input guard redacts before the agent runs, not after.

## Weakest row and the gate I added
**Weakest row: travel preferences in memory.** A saved fact was kept forever unless the traveller
said "forget", so a preference given once in 2026 could steer a plan years later, and personal data
stayed longer than needed.

**Smallest fence:** `remember_fact` now saves every fact with `expires = today + 90 days`
(`FACT_DAYS` in `kit_memory.py`); the existing read guard already refuses expired entries.

**Proof** (`gate_proof.txt`, regenerate with `python evidence/make_offline_evidence.py`):
```
remember_fact -> saved seat = aisle; stored with expires=<today + 90 days>
recall today        -> aisle
recall on <day 91>  -> None  (blocked: expired on <today + 90 days>)
card number write   -> error: not stored - looks sensitive
```
The same file shows the approval gate blocking an unapproved booking (logged with who said no, and no
`bookings.json` written) and the allow-list refusing a tool that is not registered.
