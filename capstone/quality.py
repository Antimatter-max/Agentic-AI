"""
quality.py - planning and reflection for the Trip Planner (Sessions 9-10).

    python run_demo.py --plan       plan -> show it -> you approve -> execute each step -> answer
    python run_demo.py --reflect    answer -> CODE verifier -> rubric critic -> revise (max 2)

Planner: used for multi-part goals (golden tasks G2 and G8: flight + hotel + conversion + sum).
A one-tool question (G1, G6) does not need a plan, so the default mode is the plain ReAct loop.

Reflection: the verifier below is code, so it runs first and costs nothing. The model critic
only runs when the code finds nothing, and it judges against RUBRIC using the tool results.
"""
import re

from kit_planner import ask_plan_ok, run_plan
from kit_reflect import reflect

RUBRIC = [
    "Every flight or hotel id in the answer appears in a tool result",
    "Every price is given in AED, converted with convert_currency when the tool price was not AED",
    "The total equals the sum of the parts it lists",
    "It says clearly whether the plan fits the traveller's budget, if a budget was given",
    "Policy facts carry a [source id] from search_travel_policy, or the answer says it does not know",
]

ITEM_RE = re.compile(r"\b(?:FL|HT)-[A-Z]{3}-\d{2,3}\b")
FOREIGN_RE = re.compile(r"\b\d+(?:\.\d+)?\s?(OMR|QAR|BHD|USD)\b")
AED_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?AED")


def _tool_text(agent):
    return " ".join(str(s.get("observation")) for s in getattr(agent, "trace", []) if s.get("action"))


def verify_trip(answer, agent):
    """Code checks on a draft answer. Returns a list of problems ([] = nothing found)."""
    answer, seen = str(answer or ""), _tool_text(agent)
    used = [s["action"] for s in getattr(agent, "trace", []) if s.get("action")]
    problems = []
    for item in sorted(set(ITEM_RE.findall(answer))):
        if item not in seen:
            problems.append(f"{item} is not in any tool result - do not invent ids")
    if FOREIGN_RE.search(seen) and AED_RE.search(answer) and "convert_currency" not in used:
        problems.append("prices came back in OMR/QAR/BHD but convert_currency was never called")
    if "convert_currency" in used:
        tool_aed = {float(x.replace(",", "")) for x in AED_RE.findall(seen)}
        parts = [float(x.replace(",", "")) for x in AED_RE.findall(answer)]
        if len(parts) >= 3 and tool_aed:
            total, rest = parts[-1], parts[:-1]
            if abs(sum(p for p in rest if p in tool_aed) - total) > 0.05 and total not in tool_aed:
                problems.append(f"the total {total:.2f} AED is not the sum of the converted parts")
    if re.search(r"\b(booked|reserved)\b", answer, re.I) and "BK-" not in seen and "book_item" in used:
        problems.append("the answer says booked, but no booking reference came back")
    return problems


def plan_and_run(agent, goal, approve_plan=ask_plan_ok):
    """Plan-then-execute with a human look at the plan. Returns the answer text."""
    out = run_plan(agent, goal, approve_plan=approve_plan)
    return out["answer"]


def reflect_and_run(agent, goal):
    """Answer, then review. An 'unverified' answer is labelled, never shipped silently."""
    out = reflect(agent, goal, rubric=RUBRIC, verifier=verify_trip, budget=2)
    if out["status"] == "unverified":
        return out["answer"] + "\n\n(Note: this plan did not pass my own review - please double-check the prices.)"
    return out["answer"]
