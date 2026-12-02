"""
02 · Planner agent — plan -> execute -> synthesise.  (my version; not in the course repo)

The course README lists this file but the repo does not ship it, so this is my own
60-line take on the idea. The kit's kit_planner.py is the full version I use in the
capstone; this file shows the concept with nothing hiding it.

    PLAN        ask the model for a JSON list of small steps (data, not prose)
    CHECK       every step names a real tool (or null) - reject invented tools
    EXECUTE     run each step with the ReAct agent, passing earlier results along
    SYNTHESISE  one final answer from the step results

Run:  python skeleton/02_planner_agent.py      (needs a Groq key; tools are offline)
"""
import json, re
from _react_core import make_agent

PLAN_PROMPT = """You plan for an agent with these tools: {tools}.
Goal: {goal}
Reply with ONLY JSON: {{"steps": [{{"id": 1, "task": "...", "tool": "<tool name or null>"}}]}}
Use 2-5 small steps. Never invent tools."""


def make_plan(agent, goal):
    names = [s["function"]["name"] for s in agent.schemas]
    text = agent.client.get_completion(PLAN_PROMPT.format(tools=", ".join(names), goal=goal),
                                       temperature=0.0, max_tokens=400) or ""
    match = re.search(r"\{.*\}", text, re.S)                       # tolerate chatter
    try:
        steps = json.loads(match.group(0))["steps"] if match else []
    except (ValueError, KeyError):
        steps = []
    bad = [s for s in steps if s.get("tool") not in names + [None]]
    return steps, bad                                               # CHECK result


def run_plan(goal):
    agent = make_agent()
    steps, bad = make_plan(agent, goal)
    print("PLAN:", json.dumps(steps, indent=1))
    if not steps or bad:
        print("Plan rejected (empty or invented tools) -> falling back to plain ReAct.")
        return agent.run(goal)
    results = []
    for s in steps:                                                 # EXECUTE
        context = "\n".join(f"Step {r['id']} result: {r['out']}" for r in results)
        out = agent.run(f"Overall goal: {goal}\n{context}\nNow do ONLY this step: {s['task']}")
        print(f"  step {s['id']}: {s['task']} -> {out}")
        results.append({"id": s["id"], "out": out})
    summary = "\n".join(f"{r['id']}. {r['out']}" for r in results)  # SYNTHESISE
    return agent.client.get_completion(
        f"Goal: {goal}\nStep results:\n{summary}\nWrite the final answer in 2 sentences, "
        "using only these results.", temperature=0.0, max_tokens=200)


if __name__ == "__main__":
    print("\nFINAL:", run_plan("Which is cheaper for 3 nights from Dubai: Muscat or Doha, "
                               "flight plus hotel? Give both totals."))
