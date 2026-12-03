# Week 4 notes - memory, state and retrieval

## Session 12 - Lab 1: the job that paid twice (`labs/lab_state/job.py`)
- **What went wrong:** after a crash the program started again from the first supplier,
  because nothing told it who was already paid, so the bank paid some suppliers twice.
- **Fix:** `done.txt` records each supplier right after the payment succeeds; a restart
  skips them. Stretch (`--hard`): the network can fail *after* the bank paid, so `done.txt`
  never hears about it. Passing `key="pay-<name>"` lets the bank refuse the duplicate.
- **Checks:** all 3 pass in normal mode and with `--hard`.
- **What I learned:** a program that may be interrupted must write down what it finished,
  somewhere that outlives the program, before it moves on.

## Session 12 - Lab 2: the chatbot that forgets (`labs/lab_memory/chat.py`)
- **Wrong lines before the fix:** "What's my name?" after 5 more turns (window of 2 had
  dropped it), and every question after a restart (nothing was saved to disk).
- **Fix:** window 20, facts saved to `facts.json` with replace-on-update, and `forget`
  deletes the fact AND every recent turn that states it or mentions its value.
- **Checks:** all 6 pass.
- **Why a bigger window does not solve a restart:** the window is in RAM; a restart empties
  it whatever its size. Only a file (or database) survives.

## Session 13 - Lab 1: search (`labs/lab_search/`)
- **Before:** every query returned the long catch-all docs G1-G3. A plain dot product
  rewards long vectors, i.e. long documents.
- **Fix:** cosine with numpy, `MIN_SCORE = 0.3`, `is_hit()` (out-of-scope = no results).
  All 3 checks pass; stand-in A gets recall@3 7/10.
- **Still wrong (query 5, "How do I get my money back?"):** the query only touches the
  RETURN concept; the right answer talks about refunds/payment, so a returns page wins.
  A vocabulary gap, not a ranking bug.
- **Part B (model choice):** I added `paraphrase-multilingual-MiniLM-L12-v2` as the third
  model. Live run: MiniLM **10/10** (right answers 0.40-0.85, out-of-scope 0.09),
  bge-small **9/10** (misses q10, out-of-scope 0.43, above MIN_SCORE 0.30), multilingual **10/10**
  (0.38-0.80, out-of-scope 0.13). `MY_PICK = "MiniLM"`: tied best, the clearest gap to off-topic
  questions, smallest and fastest, free and local. It is also what the capstone uses.
- **MIN_SCORE 0.3 is not right for every model:** stand-in B's out-of-scope question scores
  0.46, above 0.3, so it would answer "the capital of France" with a product page. The
  floor has to sit between that model's out-of-scope score and its right-answer scores.

## Session 13 - Lab 2: chunking (`labs/lab_chunking/`)
| Config | Chunks | recall@3 |
|---|---|---|
| small (60 words, overlap 9) | 353 | 10/20 |
| medium (120 words, overlap 15) | 173 | 8/20 |
| structure (per heading, `Title > Section:`) | 352 | **19/20** |
- **Why each failure type missed:** A1 (split fact) - the two sentences landed in different
  fixed chunks; C3 (buried note) - a short note drowned in a long chunk; B1 (same section
  name on every page) - the "Premium support" chunk did not say which product it was about.
- **Still missed by every config, B6:** all 40 "Premium support" chunks are almost identical,
  and the stand-in embedding gives the product name little weight, so three other products'
  sections outrank the Umbra E7's. Fix ideas: a metadata filter on the product, or keyword
  re-ranking on the product name.
- **Why structure-aware won:** the other chunks did not know which page and section they
  came from.

## Session 13 - Lab 3: filter + search box (`labs/lab_filter/`)
- **Before the fix:** a billing question got documents from every department, because the
  shared phrases ("how long does processing take") match all of them.
- **Filter before vs after ranking:** with 4 billing docs among 44, keeping the top 3 first
  can leave zero billing docs to filter; filtering first means the top 3 are all billing.
  All 3 checks pass (recall@3 12/12 with the filter).
- **Gradio app:** Textbox + Dropdown (empty = all) -> Dataframe; `--check` passes.

## Session 11 activities (memory pressure, poisoned store)
Both are tied to your **roster number** and graded against your own sealed run with a real
model, so I have not produced them. Run them yourself (`python make_case.py`,
`python run_eval.py`, then `make_store.py` / `ablate.py`) and fill
`evidence/s11/*.json`. The poisoned-store rules are implemented for real in the capstone's
`kit_memory.FactStore.problem()` (scope, expiry, sensitive values, untrusted instructions).

## Apply to my project (S11 + S12)
- **Remembers:** budget, home airport, seat and hotel preferences, travel dates.
- **Never stores:** card numbers, passport numbers, passwords, text copied from tools or
  web pages (the write-time guard refuses them).
- **Expiry:** trip dates expire on the trip date; preferences last until the user changes or
  forgets them.
- **Restart-safe:** `book_item` is registered `once=True` and journaled (`kit_state.py`).
- **Test over two runs:** see `capstone/tests/test_offline.py`
  (`test_memory_survives_restart_and_really_forgets`, `test_journal_books_once_across_restart`).
- **Hazard my agent could suffer:** a stale budget - a user's old budget recalled for a new
  trip. Mitigation: the prompt marks facts as evidence with their date, and the agent asks
  when a recalled budget is older than the current conversation.
