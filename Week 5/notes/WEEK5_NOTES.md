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
  Live run (local all-MiniLM-L6-v2): vector only **8/10** (misses "The display says E-4210" at
  rank 25 and "What is part PN-30471?" at rank 4); re-ranked at 0.25 **9/10** (the part number is
  rescued by the exact keyword). Weight table: 0.00 8, 0.25 9, 0.50 7, 0.75 7, 1.00 5.
  **Which question got worse when keywords counted more, and why?** The script prints only the
  totals, so this is my reading, not a printed result: the plain-language questions such as "Can I get
  my money back?" share no words with the refund chunk, so as the keyword share grows, chunks that
  repeat common words ("my", "get", product names) outrank it. Keywords rescue codes like PN-30471
  and hurt paraphrases: a small weight (0.25) gets the benefit without the cost.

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
