"""
run_demo.py - the UAE Trip Planner, end to end (the 90-second demo / the live presentation run).

    python run_demo.py                 # chat: suggested goals, memory across runs, approval prompt
    python run_demo.py --team          # same, but routed through the supervisor + roles (roles.py)
    python run_demo.py --mcp           # flights + hotels served by mcp_trip_server.py
    python run_demo.py --plan          # plan first, you approve the plan, then it runs (quality.py)
    python run_demo.py --reflect       # every answer is checked by code + a rubric critic (quality.py)

Every turn: input guard -> agent (skills, tools, approval gate, budgets) -> output guard.
The last run's trace is saved to trace.json.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from display import for_terminal
from guards import guarded
from kit_memory import ConversationMemory, FactStore
from project import make_agent, human_approver, system_prompt
from utils.cli import ask_goal

SUGGESTIONS = [
    "I have 2500 AED for 2 nights in Muscat next week. What's the cheapest flight and hotel?",
    "Do I need a visa for Oman, and how much is a checked bag on Gulf Hop?",
]


def main():
    team = "--team" in sys.argv
    store = FactStore(os.path.join(HERE, "memory.json"), user_id="traveller")
    mem = ConversationMemory(max_turns=8)
    approve = human_approver("traveller (terminal)")
    agent = make_agent(approve=approve, store=store, memory=mem, use_mcp="--mcp" in sys.argv)
    handoff, guard_log = None, []
    goal = ask_goal(SUGGESTIONS)
    while goal:
        if team:
            from roles import desk
            def run(text):
                nonlocal handoff
                answer, route, handoff = desk(text, approve=approve, last_handoff=handoff)
                print(f"  (routed to: {route})")
                return answer
        else:
            def run(text):
                agent.system = system_prompt(store, mem)       # fresh facts + recent turns each turn
                if "--plan" in sys.argv:
                    from quality import plan_and_run
                    return plan_and_run(agent, text)
                if "--reflect" in sys.argv:
                    from quality import reflect_and_run
                    return reflect_and_run(agent, text)
                return agent.run(text)
        out = guarded(goal, run, agent_fn=lambda: agent, log=guard_log)
        print(f"\nPLANNER ({out['status']}):\n{for_terminal(out['answer'])}")
        if not team:
            agent.print_trace()
            print("REPORT:", agent.report)
            agent.save_trace(os.path.join(HERE, "trace.json"))
        mem.add_turn(goal, out["answer"])
        try:
            goal = input("\nReply / new goal (Enter to finish): ").strip()
        except EOFError:
            goal = ""
    agent.finish_job()
    if agent.approval_log:
        print("\nApproval log:", agent.approval_log)


if __name__ == "__main__":
    main()
