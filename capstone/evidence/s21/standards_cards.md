# Standards cards - UAE Trip Planner (Session 21)

> **Before you submit:** the handout asks for each card in *your own words, from the publisher's own
> page*, with the URL and the date you read it. These cards were drafted with an AI assistant (see
> `REASONING_LOG.md`) and the publisher pages could not be opened from the build machine. Open each
> URL, check every line against it, rewrite anything in your own words, and fill in "Read on".

## Card 1 - ISO/IEC 42001:2023, AI management systems
- **Publisher page:** https://www.iso.org/standard/42001 (ISO catalogue page; the full text is paid, so
  this card is based on the catalogue summary) - **Read on:** ____
- **What it is:** a management-system standard (like ISO 27001 for security) for an organisation that
  builds or uses AI. It asks for a written AI policy, named roles and responsibilities, risk and impact
  assessment, controls across the AI life cycle, monitoring, and continual improvement
  (plan-do-check-act). It can be certified.
- **Who it is for:** the organisation running the agent, not the model itself.

| Control area (my summary) | Where my project does it |
|---|---|
| Policy and scope of the AI system | `PROJECT_SPEC.md` sections 1, 6, 7 (pitch, never-do list, out of scope) |
| Roles and responsibilities | `roles.py` per-role tool lists; the approval log names who approved |
| AI risk assessment | `evidence/s21/governance_map.md`; risk list in `PRESENTATION.md` |
| Impact on people | bookings only after a human yes; refunds always go to a person |
| Life-cycle controls / verification | `tests/test_offline.py`, `golden_tasks.json`, `quality.verify_trip` |
| Data for AI systems | `kit_memory.py` guards, 90-day expiry, card numbers never stored |
| Monitoring and records | `trace.json`, LangSmith traces, approval log, guard log |
| Continual improvement | capability map repairs with before/after (`evidence/s20/`) |

## Card 2 - NIST AI Risk Management Framework 1.0 (AI RMF 1.0, January 2023)
- **Publisher page:** https://www.nist.gov/itl/ai-risk-management-framework - **Read on:** ____
- **What it is:** a free, voluntary US framework for managing the risks of AI systems. Four functions:
  **Govern** (culture, policies, accountability), **Map** (context, intended use, who could be harmed),
  **Measure** (test and track risks with metrics), **Manage** (prioritise, act on, and monitor risks).
  It describes trustworthy AI as valid and reliable, safe, secure and resilient, accountable and
  transparent, explainable and interpretable, privacy-enhanced, and fair.

| Function | Where my project does it |
|---|---|
| Govern | one named owner decides to ship (me); approval log with who; kill switch |
| Map | `PROJECT_SPEC.md` user and situation; governance map of every data item |
| Measure | golden tasks (8), red-team attacks (`evidence/s20/guards.md`), recall@3, steps / calls / seconds per task |
| Manage | approval gate on `book_item`, budgets, output guard escalates to a person, risk list with one control each |

## Two requirements my project would fail today, and the smallest fix
1. **Monitoring in operation (ISO 42001 monitoring / NIST Manage).** Nothing watches live runs: the
   guard log and approval log are printed, not stored or alerted on. *Smallest fix:* append both logs
   to a dated JSONL file and count escalations per day.
2. **Measured, documented evaluation before release (NIST Measure).** The golden and red-team sets
   are small (8 + 12 cases) and the red-team set is not re-run automatically after each change.
   *Smallest fix:* add the attacks from `guards.md` as a second task file to `run_eval.py` and run
   both before every commit.
