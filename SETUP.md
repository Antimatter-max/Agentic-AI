# Setup

The course README points to a `SETUP.md` that is not in the course repo; this is mine.

1. **Python 3.11+** and a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate          # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Extras by week** (install when you reach them):
   ```bash
   pip install numpy sentence-transformers gradio          # Week 4 retrieval labs
   pip install faiss-cpu chromadb                          # Week 5 vector stores
   pip install "mcp<2" langsmith                            # Week 6 MCP + tracing (course code uses FastMCP from mcp 1.x)
   pip install crewai                                      # optional; a stand-in runs without it
   ```
3. **Keys:** `cp .env.example .env`, then put your Groq key in `GROQ_API_KEY`
   (free at https://console.groq.com/keys). Add `LANGSMITH_API_KEY` for tracing.
4. **Check:** `python "Week 1/skeleton/00_setup_check.py"` should print `[OK] Success!`.

## Provider notes
- Every chat and tool-calling lab runs on **Groq**. The course default `llama-3.3-70b-versatile`
  has been retired on Groq (a 404), so `.env` sets `LLM_MODEL=openai/gpt-oss-120b`, which passed
  all the Week 1-3 labs in a live run.
- **Groq has no embeddings endpoint.** Retrieval code here uses a local
  `sentence-transformers` model (`all-MiniLM-L6-v2`) via `EMBED_PROVIDER=local`.
  Scores differ from the trainer's OpenAI numbers; the ranking logic is the same.
- The free Groq tier has a tokens-per-minute and a daily cap. Every Groq call retries a 429
  (`LLM_MAX_RETRIES`, default 6). If evals still hit the cap, set `EVAL_LLM_MODEL` for
  `capstone/run_eval.py` only (for example `openai/gpt-oss-20b`).
- **LangSmith:** set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY`. If every upload gets
  `403 Forbidden`, the key is for another region: set `LANGSMITH_ENDPOINT` to
  `https://eu.api.smith.langchain.com` or `https://apac.api.smith.langchain.com` (this project's
  account is APAC).
