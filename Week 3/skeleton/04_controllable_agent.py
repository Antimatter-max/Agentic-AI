"""
04 · Controllable agent + comparing variants.  (my version)

Not shipped in the course repo, so this is mine. A controllable agent ALWAYS stops,
and tells you WHY:  goal_reached | step_budget | tool_budget | repeat_guard.
Then: run two variants (with / without "think step by step") on the same tasks and
compare steps, tool calls and pass rate - the first taste of evaluation.

Run:  python skeleton/04_controllable_agent.py
"""
import json
from _react_core import ReActAgent, REACT_SYSTEM, flight_price, hotel_price, FLIGHT_SCHEMA, HOTEL_SCHEMA


class ControlledAgent(ReActAgent):
    def __init__(self, system=REACT_SYSTEM, max_steps=6, max_tool_calls=8):
        super().__init__(system=system)
        self.max_steps, self.max_tool_calls = max_steps, max_tool_calls
        self.report = {}

    def run(self, goal):
        messages = [{"role": "system", "content": self.system}, {"role": "user", "content": goal}]
        seen, calls, self.trace = {}, 0, []
        for step in range(1, self.max_steps + 1):
            self.report = {"steps": step, "tool_calls": calls}
            result = self.client.chat(messages, tools=self.schemas)
            if not result.wants_tools:
                self.report["stop"] = "goal_reached"
                return result.text
            messages.append(result.raw_message)
            for call in result.tool_calls:
                key = (call.name, json.dumps(call.arguments, sort_keys=True))   # tool + args
                seen[key] = seen.get(key, 0) + 1
                if seen[key] >= 3:
                    self.report["stop"] = "repeat_guard"
                    return "Stopped: the same call was repeated 3 times."
                if calls >= self.max_tool_calls:                               # >= not >
                    self.report["stop"] = "tool_budget"
                    return "Stopped: tool-call budget used up."
                obs = ("error: you already made this call; use the earlier result"
                       if seen[key] == 2 else self._run_tool(call))
                calls += 1
                self.report["tool_calls"] = calls
                self.trace.append({"thought": "", "action": call.name, "args": call.arguments,
                                   "observation": obs})
                messages.append({"role": "tool", "tool_call_id": call.id, "content": str(obs)})
        self.report["stop"] = "step_budget"
        return "Stopped: step budget reached."


TASKS = [("Muscat flight + 2 hotel nights from Dubai: total?", "1040"),
         ("Doha flight + 3 hotel nights from Dubai: total?", "1875"),
         ("Cheaper for 1 night from Dubai, Muscat or Salalah?", "Muscat")]

VARIANTS = {"A: step by step": REACT_SYSTEM,
            "B: weak prompt": "You are an assistant with tools. Answer the user."}


def compare():
    print(f"{'variant':<18}{'task':<6}{'pass':<6}{'steps':>6}{'calls':>6}  stop")
    for name, system in VARIANTS.items():
        for i, (goal, expected) in enumerate(TASKS, 1):
            a = ControlledAgent(system=system)
            a.register(flight_price, FLIGHT_SCHEMA)
            a.register(hotel_price, HOTEL_SCHEMA)
            ans = a.run(goal) or ""
            ok = expected.lower() in ans.replace(",", "").lower()
            print(f"{name:<18}T{i:<5}{'PASS' if ok else 'FAIL':<6}{a.report['steps']:>6}"
                  f"{a.report['tool_calls']:>6}  {a.report['stop']}")


if __name__ == "__main__":
    compare()
