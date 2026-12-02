"""
Shared pieces for my 02-04 files: the ReAct agent from 01 plus offline demo tools.
(01_react_agent.py has a digit in its name, so it cannot be imported directly.)
"""
import importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
_spec = importlib.util.spec_from_file_location("react01", os.path.join(HERE, "01_react_agent.py"))
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

ReActAgent = _mod.ReActAgent
REACT_SYSTEM = _mod.REACT_SYSTEM

# Offline, deterministic tools: a tiny trip-pricing world (the shape of my capstone).
FLIGHTS = {("dubai", "muscat"): 420, ("dubai", "doha"): 510, ("dubai", "salalah"): 690}
HOTELS = {"muscat": 310, "doha": 455, "salalah": 280}          # AED per night


def flight_price(origin: str, destination: str):
    if not all(isinstance(x, str) and x.strip() for x in (origin, destination)):
        return "error: origin and destination must be city names"
    p = FLIGHTS.get((origin.strip().lower(), destination.strip().lower()))
    return f"{p} AED return" if p else f"error: no flights {origin} -> {destination}"


def hotel_price(city: str, nights: int):
    if not isinstance(city, str) or not city.strip():
        return "error: city must be a name"
    if not isinstance(nights, int) or nights < 1:
        return "error: nights must be a whole number >= 1"
    p = HOTELS.get(city.strip().lower())
    return f"{p * nights} AED for {nights} nights" if p else f"error: no hotels in {city}"


def _schema(name, desc, props, req):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": req}}}


FLIGHT_SCHEMA = _schema("flight_price", "Return-flight price in AED between two cities.",
                        {"origin": {"type": "string"}, "destination": {"type": "string"}},
                        ["origin", "destination"])
HOTEL_SCHEMA = _schema("hotel_price", "Total hotel price in AED for a city and number of nights.",
                       {"city": {"type": "string"}, "nights": {"type": "integer"}}, ["city", "nights"])


def make_agent(system=REACT_SYSTEM):
    agent = ReActAgent(system=system)
    agent.register(flight_price, FLIGHT_SCHEMA)
    agent.register(hotel_price, HOTEL_SCHEMA)
    return agent
