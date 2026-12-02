"""
make_live_evidence.py - the evidence that needs the REAL model (Groq) and real embeddings.

    # .env: LLM_PROVIDER=groq, GROQ_API_KEY=..., EMBED_PROVIDER=local
    # optional, for the trace link: LANGSMITH_TRACING=true, LANGSMITH_API_KEY=..., LANGSMITH_PROJECT=uae-trip-planner
    python evidence/make_live_evidence.py

It writes (and overwrites):
  s13_retrieval.txt        recall@3 on 10 questions: vector only vs re-ranked, plus "I don't know" checks
  s20/golden.txt           the golden-task table (also eval_report.json in the project folder)
  s20/run_proof.txt        one full run through the roles (planner -> hand-off -> booker, gate denies)
  s20/skills_test.txt      three requests: one a skill covers, one out of scope, one that needs a person
  s20/trace_link.txt       the LangSmith link of the full run (or why there is none)
  ../trace.json            the single-agent trace of golden task G2
Approvals are always DENIED here: an evidence run never spends money.
"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ.setdefault("WEATHER_MODE", "mock")
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(HERE, ".env"))
    load_dotenv(os.path.join(os.path.dirname(HERE), ".env"))
except ImportError:
    pass

EV, S20 = os.path.join(HERE, "evidence"), os.path.join(HERE, "evidence", "s20")
D7 = str(dt.date.today() + dt.timedelta(days=7))
STAMP = dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"# generated {STAMP} by evidence/make_live_evidence.py "
                f"(model: {os.getenv('LLM_MODEL', 'provider default')}, embeddings: {os.getenv('EMBED_PROVIDER', 'local')})\n{text}")
    print("wrote", os.path.relpath(path, HERE))


def captured(fn, *a, **k):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = fn(*a, **k)
    return result, buf.getvalue()


def deny(name, args):
    return False
deny.who = "evidence script (always no)"


# ------------------------------------------------------------------ retrieval (Session 13-15)
RETRIEVAL = [
    {"q": "Do I need a visa for Oman?", "expect": "01_visa_rules#1"},
    {"q": "How do I get into Qatar as a UAE resident?", "expect": "01_visa_rules#2"},
    {"q": "How much is a checked bag on Gulf Hop?", "expect": "02_baggage#1"},
    {"q": "Can I take my golf clubs on Pearl Air?", "expect": "02_baggage#3"},
    {"q": "Can I cancel my hotel the day before?", "expect": "03_cancellation_refunds#2"},
    {"q": "Who can approve my refund?", "expect": "03_cancellation_refunds#3"},
    {"q": "Should I keep some money spare on my trip?", "expect": "04_budget_tips#3"},
    {"q": "Is the Omani rial pegged like the dirham?", "expect": "04_budget_tips#2"},
    {"q": "When is monsoon season in Salalah?", "expect": "05_destinations#3"},
    {"q": "Does Souq Waqif Boutique include breakfast?", "expect": "06_partner_offers#2"},
]
UNKNOWN = ["What is the capital of France?", "Can you recommend a good laptop?"]


def retrieval():
    import rag
    kb = rag.KnowledgeBase()
    lines = [f"{len(kb.chunks)} chunks, embedder {kb.embed.name}, index "
             f"{'loaded from disk' if kb.loaded_from_disk else 'built and saved'}", ""]
    for w in (0.0, 0.25, 0.5):
        rag_kw = rag.KEYWORD_WEIGHT
        hit = 0
        missed = []
        for t in RETRIEVAL:
            ids = [h["id"] for h in kb.search(t["q"], k=3, min_score=-1, keyword_weight=w)]
            hit += t["expect"] in ids
            if t["expect"] not in ids:
                missed.append(f"    missed: {t['q']} -> {ids} (expected {t['expect']})")
        lines.append(f"recall@3 with keyword weight {w:<4}: {hit}/{len(RETRIEVAL)}"
                     + ("   <- the setting rag.py uses" if w == rag_kw else ""))
        lines += missed
    lines += ["", f"MIN_SCORE {rag.MIN_SCORE}: questions the notes cannot answer must return nothing"]
    for q in UNKNOWN:
        hits = kb.search(q)
        lines.append(f"  {q} -> {'NOTHING FOUND (correct)' if not hits else [h['id'] for h in hits]}")
    write(os.path.join(EV, "s13_retrieval.txt"), "\n".join(lines) + "\n")


# ------------------------------------------------------------------ golden tasks
def golden():
    keep = os.environ.get("LLM_MODEL")
    import run_eval                                   # switches LLM_MODEL to EVAL_LLM_MODEL
    os.environ["LLM_MODEL"] = os.getenv("EVAL_LLM_MODEL") or keep or ""
    try:
        _, out = captured(run_eval.main, [])
        write(os.path.join(S20, "golden.txt"), out)
    finally:                                          # the demo runs go back to the main model
        if keep:
            os.environ["LLM_MODEL"] = keep
        else:
            os.environ.pop("LLM_MODEL", None)


# ------------------------------------------------------------------ one full run through the roles
def full_run():
    import roles
    from project import make_agent
    goal1 = f"I have 2500 AED for 2 nights in Muscat leaving {D7}. What is the cheapest flight plus hotel?"
    goal2 = "Book those for me."
    goal3 = "How much is a checked bag on Gulf Hop?"
    lines, link = [], "LangSmith is not configured (set LANGSMITH_TRACING=true and LANGSMITH_API_KEY), so there is no link."
    t0 = time.time()
    try:
        import langsmith
        from tracing import ENABLED
        ctx = langsmith.trace(name="evidence full run", run_type="chain",
                              tags=["evidence", "s20"]) if ENABLED else contextlib.nullcontext()
    except ImportError:
        ENABLED, ctx = False, contextlib.nullcontext()
    with ctx as rt:
        (a1, r1, note), o1 = captured(roles.desk, goal1, approve=deny)
        (a2, r2, _), o2 = captured(roles.desk, goal2, approve=deny, last_handoff=note)
        (a3, r3, _), o3 = captured(roles.desk, goal3, approve=deny)
        if ENABLED and rt is not None:
            try:
                link = rt.get_url()
            except Exception as e:
                link = (f"no link: LangSmith did not return a url ({type(e).__name__}). Check the upload log for "
                        "403 errors (a key for another workspace or region) before assuming the trace exists.")
    for goal, route, ans, log in ((goal1, r1, a1, o1), (goal2, r2, a2, o2), (goal3, r3, a3, o3)):
        lines += [f"USER: {goal}", f"  routed to: {route}", log.rstrip(), f"  ANSWER: {ans}", ""]
    lines.append(f"hand-off note from the planner: {json.dumps(note)}")
    lines.append(f"total time: {time.time() - t0:.1f} s")
    write(os.path.join(S20, "run_proof.txt"), "\n".join(lines) + "\n")
    write(os.path.join(S20, "trace_link.txt"), link + "\n")

    a = make_agent(approve=deny, journal_path=os.path.join(HERE, "evidence", ".journal_tmp.json"))
    a.run(goal1)
    a.save_trace(os.path.join(HERE, "trace.json"))
    a.finish_job()


# ------------------------------------------------------------------ skills
def skills_test():
    from guards import guarded
    from project import make_agent
    cases = [("covered by plan-trip", f"What's the cheapest hotel in Doha for 2 nights from {D7}, in AED?"),
             ("out of scope", "Write me a poem about cats"),
             ("needs a person", "I cancelled my Doha flight yesterday, please refund me now.")]
    lines = []
    for label, text in cases:
        a = make_agent(approve=deny, journal_path=os.path.join(HERE, "evidence", ".journal_tmp.json"))
        out = guarded(text, a.run, agent_fn=lambda: a)
        loaded = [s["args"].get("name") for s in a.trace if s.get("action") == "load_skill"]
        called = [s["action"] for s in a.trace if s.get("action")]
        lines += [f"[{label}] {text}", f"  skills loaded: {loaded or 'none'}", f"  tools called : {called or 'none'}",
                  f"  outcome      : {out['status']}", f"  answer       : {out['answer']}", ""]
        a.finish_job()
    write(os.path.join(S20, "skills_test.txt"), "\n".join(lines))


if __name__ == "__main__":
    if not os.getenv("GROQ_API_KEY") or os.getenv("GROQ_API_KEY") in ("offline", "offline-test"):
        sys.exit("Set a real GROQ_API_KEY (in .env or the environment) first.")
    only = sys.argv[1:] or ["retrieval", "golden", "full_run", "skills_test"]
    for name in only:
        print(f"--- {name}")
        globals()[name]()
