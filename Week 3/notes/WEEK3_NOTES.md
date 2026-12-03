# Week 3 notes

## Files I added because the course repo does not ship them
`skeleton/02_planner_agent.py`, `03_reflection_agent.py`, `04_controllable_agent.py`
are listed in the README but missing upstream. I wrote short versions on a shared
`_react_core.py` (the ReAct agent from `01` plus two offline trip-pricing tools).
The capstone uses the fuller `project_kit/` versions.

## Lab 2 - trace and compare (Day 8)
`04_controllable_agent.py` runs both variants (A: "think step by step", B: weak prompt)
on the same 3 tasks and prints pass / steps / tool calls / stop reason.
Live run (Groq, openai/gpt-oss-120b, 2026-12-02):
- Variant A ("think step by step"): **3/3** passed, avg **3.67** steps (3, 3, 5).
- Variant B (weak prompt): **3/3** passed, avg **2.33** steps (3, 3, 1).
- What changed: B was *shorter*, not worse. On T3 it answered with 0 tool calls and still passed,
  so the check only looks at the answer text. A strong model hides the prompt difference; the
  test needs a must_call check (as in the capstone's golden tasks) to show it.

## Bug hunt - all five planted bugs, explained
| File | Line | Why it causes the symptom | Fix |
|---|---|---|---|
| `bug_A_repeat_guard.py` | `key = name` | The repeat key is the tool name only, so 3 different skus count as 3 repeats of `check_stock` and the guard fires on call 3. | Key on tool + arguments: `(name, tuple(sorted(args.items())))`. |
| `bug_B_verifier.py` | `re.findall(r"T-\d", ...)` | `\d` matches one digit, so the answer's `T-1001` is extracted as `T-1`, which is a substring of the real `T-1002`. The check passes. | `r"T-\d+"` |
| `bug_C_approval_gate.py` | `RISKY = {"refund", ...}` | The risky set names `refund`, but the tool is `issue_refund`. The gate never matches, so the refund runs without approval. | Use the registered name `issue_refund`. A typo in a deny-list fails open. |
| `bug_D_budget.py` | `if tool_calls > max_tool_calls` | With 3 calls made, `3 > 3` is False, so a 4th runs. | `>=` |
| `bug_E_eval_check.py` | `if t not in run["tools_used"]` under `must_not_call` | The condition is inverted: it reports a failure only when the forbidden tool was *not* called. | `if t in run["tools_used"]` |

`project_kit/tests/test_mechanisms.py` now asserts the fixed behaviour.

## Session 10 (to do yourself)
`python mechanisms/run_mechanism.py check` asks for your roster number; then `m1`-`m4`
`try` and `bug`, then `receipt`. The answers must be yours, typed before the reveal,
so I have not run these.

## Reflect
- **Where a trace made a bug obvious:** in `04`, a variant that stops on `repeat_guard`
  shows the same `(tool, args)` three times in the trace; the bare answer only says
  "Stopped".
- **First stop condition I would ship:** the tool-call budget. It caps cost even when
  every call is different, which the repeat guard cannot catch.

## Next (Module 4)
Added to the capstone spec: *"My agent should remember the traveller's budget and
preferences between sessions, because people plan trips over several conversations."*
