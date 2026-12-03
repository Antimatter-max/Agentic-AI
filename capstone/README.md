# UAE Trip Planner

An agent that plans and books short trips from Dubai to Muscat, Doha, Salalah or Bahrain. You say
your budget, dates and nights. It finds the cheapest flight and hotel, converts every price to AED,
checks the weather and the travel notes (visa, baggage, refunds), and books only the ids you name,
only after you approve.

```
you --> input guard --> supervisor --+--> researcher  (search_travel_policy: RAG over kb/, cites [id])
                                     +--> planner     (flights, hotels, currency, weather) --HANDOFF {"items","total_aed"}-->
                                     +--> booker      (book_item, fenced to the hand-off ids, approval gate, journal)
                          output guard <--+
```

## Run it
```bash
pip install -r requirements.txt          # from the repo root: see SETUP.md (Groq key, mcp<2)
cd capstone
python tests/test_offline.py             # 16 offline tests, no key, no network
python run_demo.py                       # chat with the agent (approval prompt on bookings)
python run_demo.py --team                # supervisor + roles      --mcp   flights/hotels over MCP
python run_demo.py --plan | --reflect    # plan-then-execute, or answer + code verifier + critic
python run_eval.py                       # golden tasks -> eval_report.json
python evidence/make_live_evidence.py    # regenerate the live evidence files (needs GROQ_API_KEY)
```

## What is in it
| Part (handout Appendix B) | Where |
|---|---|
| Spec: pitch, 6 tools, 8 golden tasks | `PROJECT_SPEC.md`, `golden_tasks.json` |
| Tools that never crash, risky one gated | `tools.py`, `kit_agent.py` (approval gate, allow-list, approval log with who) |
| Reasoning trace, planner | `kit_agent.py` trace / `trace.json`, `quality.py` (`--plan`) |
| Reflection with a verifier, budgets, repeat guard | `quality.py` (`verify_trip` + rubric), `kit_agent.Budget` |
| Memory with guards, state that survives a restart | `kit_memory.py` (scope, expiry, sensitive and injected values), `kit_state.py` journal |
| Knowledge base: saved index, citations, "I don't know" | `rag.py`, `kb/` |
| Two or more roles with a written hand-off | `roles.py` |
| A tool running as an MCP server | `mcp_trip_server.py` |
| LangSmith tracing | `tracing.py`, `evidence/s20/trace_link.txt` |
| Three skills | `skills/plan-trip`, `skills/travel-policy`, `skills/book-trip` |
| Input check, approval step, limit | `guards.py`, `book_item` gate, step / token budgets, kill switch |
| Capability map, two repairs before/after | `evidence/s20/` |
| Two standards cards, governance map with a gate | `evidence/s21/` |

## Results
| Measure | Value | Source |
|---|---|---|
| Offline tests | 17/17 | `tests/test_offline.py` |
| Golden tasks (live, gpt-oss-120b, local embeddings) | **7 of 8** as run, avg 4.5 steps; **8 of 8** when the same saved answers are re-graded with the fixed number check | `evidence/s20/golden.txt`, `golden_regraded.txt` |
| Retrieval recall@3 (all-MiniLM-L6-v2) | **10 of 10**; both out-of-scope questions return nothing | `evidence/s13_retrieval.txt` |
| Trace | LangSmith full run (3 goals, 3 roles, status success) - private to my workspace | `evidence/s20/trace_link.txt` |

G8 is the hard task: two currency conversions, an exact sum, and a budget with 10% kept spare. The
model got it right ("1 639.46 AED ... does not fit"), but wrote the number with a thin-space
thousands separator, so the check for "1639" missed it. The check now ignores digit grouping; the
re-grade (`golden_regraded.txt`) uses the saved answers, nothing was re-run. Earlier runs on the
offline stand-in embedder scored 5-6 of 8 because the knowledge-base tasks (G3, G7) found nothing.

Mock data: flights and hotels are deterministic stand-ins (prices in AED, OMR, QAR and BHD on
purpose). Weather is the real Open-Meteo API (`WEATHER_MODE=mock` for evals). Nothing real is booked.
