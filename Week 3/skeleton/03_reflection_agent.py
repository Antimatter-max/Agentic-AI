"""
03 · Reflection agent — critique -> revise -> confirm, within a budget.  (my version)

Not shipped in the course repo, so this is mine. Two rules from Session 10:
  1. Check with CODE first (cheap, exact). Only then ask a model critic.
  2. The critic must SEE THE EVIDENCE (tool results) and judge against a RUBRIC.
And one control: a reflection BUDGET (max 2 revisions). If it runs out, the status is
"unverified" - never silently "fine".

Run:  python skeleton/03_reflection_agent.py
"""
import json, re
from _react_core import make_agent

RUBRIC = ["Every price in the answer appears in the tool results",
          "The answer states the total for each option and which is cheaper"]
BUDGET = 2


def code_check(answer, trace):
    """Every number in the answer must have come out of a tool (or be a sum of two)."""
    seen = [int(n) for s in trace if s["observation"] for n in re.findall(r"\d+", str(s["observation"]))]
    sums = {a + b for a in seen for b in seen}
    claimed = [int(n) for n in re.findall(r"\d{3,}", answer or "")]
    return [f"{n} is not in any tool result" for n in claimed if n not in seen and n not in sums]


def critic(agent, goal, answer):
    evidence = "\n".join(f"{s['action']}({s['args']}) -> {s['observation']}"
                         for s in agent.trace if s["action"]) or "(no tools called)"
    text = agent.client.get_completion(
        f"TASK: {goal}\nEVIDENCE:\n{evidence}\nANSWER: {answer}\nRUBRIC:\n- " + "\n- ".join(RUBRIC)
        + '\nReply ONLY JSON: {"verdict": "CONFIRM" or "REVISE", "issues": ["..."]}',
        temperature=0.0, max_tokens=200) or ""
    m = re.search(r"\{.*\}", text, re.S)
    try:
        d = json.loads(m.group(0)) if m else {}
    except ValueError:
        d = {}
    if not d:                                        # unreadable critic != approval
        return "REVISE", ["critic reply was not valid JSON"]
    return str(d.get("verdict", "REVISE")).upper(), d.get("issues", [])


def reflect(goal):
    agent = make_agent()
    answer = agent.run(goal)
    for rnd in range(1, BUDGET + 1):
        issues = code_check(answer, agent.trace)
        verdict = "REVISE" if issues else None
        if not issues:
            verdict, issues = critic(agent, goal, answer)
        print(f"[review {rnd}] {verdict} {issues}")
        if verdict.startswith("CONFIRM"):
            return answer, "confirmed"
        agent.trace = []
        answer = agent.run(f"{goal}\nYour last answer was rejected: {'; '.join(map(str, issues))}. "
                           "Fix it, using tool results only.")
    return answer, "unverified"


if __name__ == "__main__":
    ans, status = reflect("For 2 nights from Dubai, what do Muscat and Salalah cost (flight + "
                          "hotel), and which is cheaper?")
    print(f"\nFINAL ({status}): {ans}")
