"""
03 · Agent anatomy — design a task-execution agent blueprint.

   >>> THIS IS YOUR WEEK 1 DELIVERABLE. <<<

Every agent, from a toy to a production system, is made of four parts:
    GOAL     — what it's trying to achieve (and how we know it's done)
    TOOLS    — how it acts on the world (APIs, code, search, databases)
    MEMORY   — what it remembers between steps
    ACTIONS  — the sequence of steps it takes

A worked EXAMPLE is filled in for you below. Study it, then design YOUR OWN
agent for a real, repetitive, multi-step task you'd like to automate.

-------------------------------------------------------------------
YOUR TASK
  TODO: Fill in `my_agent` with your own blueprint. Keep the task realistic
        and bounded. Be specific about `done_when` — a vague goal can't be
        evaluated. Then run the file to print your blueprint.
-------------------------------------------------------------------
No LLM/API key needed for this exercise — it's pure design.
"""

from dataclasses import dataclass, field
from typing import List


@dataclass
class AgentBlueprint:
    name: str
    goal: str
    done_when: str
    tools: List[str] = field(default_factory=list)
    memory: List[str] = field(default_factory=list)
    actions: List[str] = field(default_factory=list)

    def show(self):
        print("=" * 60)
        print(f" AGENT BLUEPRINT: {self.name}")
        print("=" * 60)
        print(f"GOAL       : {self.goal}")
        print(f"DONE WHEN  : {self.done_when}")
        print("TOOLS      :")
        for t in self.tools:
            print(f"   - {t}")
        print("MEMORY     :")
        for m in self.memory:
            print(f"   - {m}")
        print("ACTIONS    :")
        for i, a in enumerate(self.actions, 1):
            print(f"   {i}. {a}")
        print()


# ---------------------------------------------------------------------------
# WORKED EXAMPLE (already complete) — a restaurant-booking agent
# ---------------------------------------------------------------------------
example = AgentBlueprint(
    name="Restaurant Booking Agent",
    goal="Book a dinner table for 4 people this Friday at 8 PM near the user.",
    done_when="A confirmed booking (with a reference number) exists, or the user is told none is available.",
    tools=[
        "restaurant_search(area, cuisine) -> list of places",
        "check_availability(place, date, time, party_size) -> bool",
        "make_booking(place, date, time, party_size) -> confirmation",
    ],
    memory=[
        "User preferences (cuisine, budget, location)",
        "Places already tried (so it doesn't repeat)",
        "The current best candidate",
    ],
    actions=[
        "Search restaurants matching the user's preferences",
        "For each candidate, check availability for Friday 8 PM, party of 4",
        "If available, make the booking and return the confirmation",
        "If none available, report back and suggest alternative times",
    ],
)


# ---------------------------------------------------------------------------
# YOUR BLUEPRINT — TODO: design an agent of your own
# ---------------------------------------------------------------------------
my_agent = AgentBlueprint(
    name="UAE Trip Planner",
    goal=("Plan a 2-4 night trip from Dubai for one traveller, within an AED budget the user gives, "
          "and book it only after the user approves."),
    done_when=("The user has an itinerary (flight + hotel + weather note) whose total in AED is at or under "
               "budget, and either a booking reference for each item they approved, or a clear message "
               "that nothing fits the budget."),
    tools=[
        "search_flights(origin, destination, date) -> list of flights with price",
        "search_hotels(city, nights) -> list of hotels with price per night",
        "get_weather(city, date) -> forecast (real Open-Meteo API, no key)",
        "convert_currency(amount, from, to) -> amount in AED",
        "book_item(item_id) -> booking reference   [RISKY: spends money, needs approval]",
    ],
    memory=[
        "The user's budget, dates and preferences (e.g. 'no red-eye flights')",
        "Options already checked, so it does not search the same thing twice",
        "The running total in AED for the current plan",
        "Which items the user approved, so a restart never books twice",
    ],
    actions=[
        "Read the budget, destination and dates from the request (ask if one is missing)",
        "Search flights, then hotels for the chosen dates",
        "Convert prices to AED and add up the cheapest combination",
        "Check the weather; if rain is likely, add an indoor plan",
        "Show the plan with the total and ask for approval",
        "On approval, book each item once and return the references",
    ],
)

if __name__ == "__main__":
    example.show()
    my_agent.show()
