"""
run_eval.py - golden tasks -> pass-rate table -> eval_report.json  (kit_eval, with dates filled in).

Goals use {D5} / {D7} for "5 / 7 days from today", so the tasks stay valid on any day.
Weather runs in mock mode during evals: an eval must be repeatable.
Approvals are always DENIED in an eval: never approve real actions in a test.

    python run_eval.py                 # all 8 tasks
    python run_eval.py G2 G4           # only some
    python run_eval.py --label v2      # name the run (saved in eval_report.json)
"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("WEATHER_MODE", "mock")
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(HERE, ".env")) or load_dotenv(os.path.join(os.path.dirname(HERE), ".env"))
except ImportError:
    pass
# Evals run many tasks back to back: a smaller model keeps them under Groq's free rate limit.
if os.getenv("EVAL_LLM_MODEL"):
    os.environ["LLM_MODEL"] = os.environ["EVAL_LLM_MODEL"]
from kit_eval import run_eval
from project import make_agent


def fill(goal):
    t = dt.date.today()
    return goal.replace("{D5}", str(t + dt.timedelta(days=5))).replace("{D7}", str(t + dt.timedelta(days=7)))


def main(argv):
    label = argv[argv.index("--label") + 1] if "--label" in argv else "trip-planner"
    only = [a for a in argv if a.startswith("G")]
    tasks = json.load(open(os.path.join(HERE, "golden_tasks.json")))
    tasks = [dict(t, goal=fill(t["goal"])) for t in tasks if not only or t["id"] in only]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(tasks, f)

    def fresh():
        a = make_agent(approve=None, journal_path=os.path.join(tempfile.mkdtemp(), "j.json"))
        return a
    return run_eval(fresh, tasks_path=f.name, label=label, out=os.path.join(HERE, "eval_report.json"))


if __name__ == "__main__":
    main(sys.argv[1:])
