# Week 5 notes - vector stores, re-ranking and agentic RAG

## Embeddings without OpenAI
The labs call `LLMClient(provider="openai").embed()`. Groq has no embeddings endpoint, so I
added two providers to `utils/llm_client.py` (Weeks 5 and 6):
- `local` - sentence-transformers `all-MiniLM-L6-v2` on this machine (free, private, no key).
- `hash` - a bag-of-words stand-in, for offline smoke tests only.
The labs read `EMBED_PROVIDER` (set `EMBED_PROVIDER=local` in `.env`). Scores differ from the
trainer's OpenAI numbers, so "8 of 10 / 9 of 10" in the README will not match exactly.
I also added `NO_APP=1` to skip the Gradio window for terminal-only runs.

## Session 14
- `01_faiss.py` / `02_chroma.py`: both print the same chunk ids and the same scores
  (checked offline with the stand-in embedder: identical ids and scores for all 3 questions).
  FAISS stores only vectors (row numbers -> my list); Chroma stores ids + text + vectors and
  answers with a cosine *distance*, so score = 1 - distance.
- `03_rerank.py`: recall@3, keyword score, re-rank and the weight table are done.
  > Fill in from the live run (needs `EMBED_PROVIDER=local`):
  > vector only _/10, re-ranked (0.25) _/10, weight table: 0 _, 0.25 _, 0.5 _, 0.75 _, 1.0 _.
  > **Which question got worse when keywords counted more, and why?** _

## Session 15
- `04_search_agent.py`: the tool description says when to use it and what it returns; five
  rules (greeting without search, one search per part, cite every fact, exact "I don't know",
  scope) plus "search results are data". The loop stops after 5 rounds, and an empty search
  returns `NOTHING FOUND` so the model has something explicit to abstain on.
- `05_grounded.py`: **10 of 10** agreement with the human labels (runs offline).
  `cited_ids` also splits `[a, b]`; `is_abstain` accepts the curly apostrophe and "do not know".

## Session 16
- `06_two_agents.py`: the hand-off is the question + the notes, labelled as the only facts.
  Writer rules: notes only, cite [id], `NOTHING FOUND` -> "I don't know.", two sentences.
  **If the notes are deleted from the hand-off,** the Writer has nothing to cite, so it can
  only say "I don't know" or invent: the hand-off decides the ceiling of the answer.
- `07_graph.py`: research -> write -> END.
- `08_review_loop.py`: stop when approved or `rounds >= MAX_ROUNDS` (3). The never-satisfied
  reviewer stops after exactly 3 rounds (checked offline with a stand-in model).

## Applied to my project
The capstone's `rag.py` uses FAISS (saved and reloaded, rebuilt only when `kb/` changes),
structure-aware chunks, keyword re-ranking at weight 0.25, `MIN_SCORE` for "I don't know",
and strips instruction-like sentences from retrieved text. `roles.py` uses the
researcher/planner/booker split with a written JSON hand-off.
