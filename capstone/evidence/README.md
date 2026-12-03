# Evidence folders

| File | Made by | Needs |
|---|---|---|
| `s13_retrieval.txt` | `make_live_evidence.py retrieval` | local embeddings (`EMBED_PROVIDER=local`) |
| `s20/capability_map.md` | written | - |
| `s20/repair1_before.txt`, `repair1_after.txt` | `make_offline_evidence.py` | nothing (offline) |
| `s20/repair2_before.txt`, `repair2_after.txt` | `make_offline_evidence.py` | nothing (offline) |
| `s20/guards.md`, `guards_output.txt` | written / `make_offline_evidence.py` | nothing (offline) |
| skills | `../skills/*/SKILL.md` (three skills), loaded by `load_skill` | - |
| `s20/skills_test.txt` | `make_live_evidence.py skills_test` | Groq key |
| `s20/run_proof.txt` | `make_live_evidence.py full_run` | Groq key |
| `s20/trace_link.txt` | `make_live_evidence.py full_run` | Groq key + LangSmith key |
| `s20/golden.txt` (+ `../eval_report.json`) | `make_live_evidence.py golden` | Groq key |
| `s21/standards_cards.md` | written (check against the publisher pages) | - |
| `s21/governance_map.md` | written | - |
| `s21/gate_proof.txt` | `make_offline_evidence.py` | nothing (offline) |

```bash
cd capstone
python evidence/make_offline_evidence.py     # always works
python evidence/make_live_evidence.py        # needs GROQ_API_KEY (and LangSmith for the link)
```
The offline files use a scripted stand-in for the model: they prove the code paths (guards, gate,
journal, sanitize), not the model's reasoning. The live files are the real model's behaviour.
