"""
tools.py - the UAE Trip Planner's hands.

Every tool follows the course's error contract: it RETURNS a value or an "error: ..."
string and never raises. Inputs are validated first (the model chose them), outputs
are validated before they are trusted.

    tool               kind     data source
    search_flights     read     mock schedule (no free real flight API)
    search_hotels      read     mock inventory
    get_weather        read     REAL Open-Meteo forecast (WEATHER_MODE=mock for repeatable evals)
    convert_currency   read     fixed rates (pegged currencies, so fixed is honest)
    book_item          WRITE    RISKY: spends money. Approval-gated + journaled (runs once per job)
    search_travel_policy read   RAG over kb/ (see rag.py)
"""
import datetime as dt
import json
import os
import re

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = float(os.getenv("TOOL_TIMEOUT", "8"))

# ---------------------------------------------------------------- mock data
CITIES = {"dubai": "DXB", "muscat": "MCT", "doha": "DOH", "salalah": "SLL",
          "bahrain": "BAH", "manama": "BAH"}

# Flights from Dubai. Prices are RETURN fares per person; currency as the airline quotes it.
FLIGHTS = [
    {"id": "FL-MCT-101", "to": "MCT", "airline": "Gulf Hop",   "depart": "07:10", "price": 420,  "currency": "AED"},
    {"id": "FL-MCT-102", "to": "MCT", "airline": "Oman Wings", "depart": "18:45", "price": 41,   "currency": "OMR"},
    {"id": "FL-DOH-201", "to": "DOH", "airline": "Pearl Air",  "depart": "09:30", "price": 510,  "currency": "AED"},
    {"id": "FL-DOH-202", "to": "DOH", "airline": "Gulf Hop",   "depart": "23:55", "price": 455,  "currency": "QAR"},
    {"id": "FL-SLL-301", "to": "SLL", "airline": "Oman Wings", "depart": "11:20", "price": 72,   "currency": "OMR"},
    {"id": "FL-BAH-401", "to": "BAH", "airline": "Pearl Air",  "depart": "14:05", "price": 640,  "currency": "AED"},
]

# Hotels: price PER NIGHT, in the local currency.
HOTELS = [
    {"id": "HT-MCT-01", "city": "MCT", "name": "Corniche Inn",       "stars": 3, "night": 32,  "currency": "OMR"},
    {"id": "HT-MCT-02", "city": "MCT", "name": "Al Bustan Suites",   "stars": 5, "night": 95,  "currency": "OMR"},
    {"id": "HT-DOH-01", "city": "DOH", "name": "West Bay Rooms",     "stars": 3, "night": 390, "currency": "QAR"},
    {"id": "HT-DOH-02", "city": "DOH", "name": "Souq Waqif Boutique","stars": 4, "night": 610, "currency": "QAR"},
    {"id": "HT-SLL-01", "city": "SLL", "name": "Khareef Lodge",      "stars": 3, "night": 28,  "currency": "OMR"},
    {"id": "HT-BAH-01", "city": "BAH", "name": "Seef Residence",     "stars": 4, "night": 38,  "currency": "BHD"},
]

# Units of AED per 1 unit of currency. All four are pegged to the US dollar, so fixed
# rates are accurate enough for a budget plan (and they keep the evals repeatable).
RATES_TO_AED = {"AED": 1.0, "USD": 3.6725, "OMR": 9.5400, "QAR": 1.0089, "BHD": 9.7400, "SAR": 0.9793}

# Weather stand-in for WEATHER_MODE=mock: deterministic, so golden tasks are repeatable.
MOCK_WEATHER = {"MCT": (31, 5), "DOH": (29, 0), "SLL": (24, 80), "BAH": (28, 10), "DXB": (30, 0)}


# ---------------------------------------------------------------- helpers
def _city_code(city):
    if not isinstance(city, str) or not city.strip():
        return None, "error: 'city' must be a city name, e.g. 'Muscat'"
    code = CITIES.get(city.strip().lower())
    if code is None and city.strip().upper() in CITIES.values():
        code = city.strip().upper()
    if code is None:
        known = ", ".join(sorted({c.title() for c in CITIES if c != "manama"}))
        return None, f"error: no service to '{city}'. Cities I cover: {known}"
    return code, None


def _date(text):
    if not isinstance(text, str):
        return None, "error: 'date' must be YYYY-MM-DD"
    try:
        d = dt.date.fromisoformat(text.strip())
    except ValueError:
        return None, f"error: '{text}' is not a date in YYYY-MM-DD form"
    if d < dt.date.today():
        return None, f"error: {d} is in the past"
    return d, None


# ---------------------------------------------------------------- tools
def search_flights(destination: str, date: str):
    """Return flights from Dubai to `destination` on `date` (return fare per person)."""
    code, err = _city_code(destination)
    if err:
        return err
    if code == "DXB":
        return "error: the trip starts in Dubai; choose a destination outside Dubai"
    d, err = _date(date)
    if err:
        return err
    rows = [f for f in FLIGHTS if f["to"] == code]
    if not rows:
        return f"error: no flights to {destination} on {d}"
    return "; ".join(f"{f['id']} {f['airline']} dep {f['depart']} return fare {f['price']} {f['currency']}"
                     for f in rows)


def search_hotels(city: str, nights: int):
    """Return hotels in `city` with total price for `nights`."""
    code, err = _city_code(city)
    if err:
        return err
    try:
        nights = int(nights)
    except (TypeError, ValueError):
        return "error: 'nights' must be a whole number"
    if not 1 <= nights <= 14:
        return "error: 'nights' must be between 1 and 14"
    rows = [h for h in HOTELS if h["city"] == code]
    if not rows:
        return f"error: no hotels found in {city}"
    return "; ".join(f"{h['id']} {h['name']} {h['stars']}* {h['night']} {h['currency']}/night "
                     f"= {h['night'] * nights} {h['currency']} for {nights} nights" for h in rows)


def convert_currency(amount: float, from_currency: str, to_currency: str = "AED"):
    """Convert an amount between AED, USD, OMR, QAR, BHD and SAR."""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return "error: 'amount' must be a number"
    if amount < 0:
        return "error: 'amount' must not be negative"
    f = str(from_currency or "").strip().upper()
    t = str(to_currency or "").strip().upper()
    if f not in RATES_TO_AED or t not in RATES_TO_AED:
        return f"error: supported currencies are {', '.join(RATES_TO_AED)}"
    value = amount * RATES_TO_AED[f] / RATES_TO_AED[t]
    return f"{amount:g} {f} = {value:.2f} {t}"


def get_weather(city: str, date: str):
    """Forecast max temperature and chance of rain for a city on a date (up to 16 days ahead)."""
    code, err = _city_code(city)
    if err:
        return err
    d, err = _date(date)
    if err:
        return err
    if (d - dt.date.today()).days > 15:
        return "error: forecasts only go 16 days ahead; ask again closer to the date"

    if os.getenv("WEATHER_MODE", "real").lower() == "mock":
        t, rain = MOCK_WEATHER[code]
        return f"{city.title()} on {d}: max {t}°C, {rain}% chance of rain (mock forecast)"

    try:                                             # real API, same contract as Week 2
        g = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                         params={"name": city, "count": 1}, timeout=TIMEOUT)
        g.raise_for_status()
        results = g.json().get("results")
        if not results:
            return f"error: could not locate {city}"
        lat, lon = results[0]["latitude"], results[0]["longitude"]
        w = requests.get("https://api.open-meteo.com/v1/forecast", timeout=TIMEOUT, params={
            "latitude": lat, "longitude": lon, "timezone": "auto",
            "daily": "temperature_2m_max,precipitation_probability_max",
            "start_date": d.isoformat(), "end_date": d.isoformat()})
        w.raise_for_status()
        daily = w.json().get("daily") or {}
        tmax = (daily.get("temperature_2m_max") or [None])[0]
        rain = (daily.get("precipitation_probability_max") or [None])[0]
        if tmax is None:
            return f"error: no forecast for {city} on {d}"
        return f"{city.title()} on {d}: max {tmax}°C, {rain if rain is not None else '?'}% chance of rain"
    except requests.exceptions.Timeout:
        return "error: the weather service timed out"
    except requests.exceptions.RequestException as e:
        return f"error: weather service unreachable ({type(e).__name__})"
    except (ValueError, KeyError, TypeError, IndexError) as e:
        return f"error: unexpected weather response: {e}"


BOOKINGS_FILE = os.path.join(HERE, "bookings.json")
ITEM_RE = re.compile(r"^(FL|HT)-[A-Z]{3}-\d{2,3}$")


def book_item(item_id: str):
    """RISKY: books one flight or hotel by id. Spends money. Gated and journaled by the agent."""
    if isinstance(item_id, str):                       # mine: models write FL\u2011MCT\u2011101 (U+2011)
        item_id = re.sub("[\u2010-\u2015\u2212]", "-", item_id)
    if not isinstance(item_id, str) or not ITEM_RE.match(item_id.strip().upper()):
        return "error: 'item_id' must look like FL-MCT-101 or HT-MCT-01"
    item_id = item_id.strip().upper()
    known = {f["id"] for f in FLIGHTS} | {h["id"] for h in HOTELS}
    if item_id not in known:
        return f"error: {item_id} is not a flight or hotel I can book"
    try:
        rows = json.load(open(BOOKINGS_FILE)) if os.path.exists(BOOKINGS_FILE) else []
    except ValueError:
        rows = []
    ref = f"BK-{1000 + len(rows) + 1}"
    rows.append({"ref": ref, "item": item_id, "at": dt.datetime.now().isoformat(timespec="seconds")})
    json.dump(rows, open(BOOKINGS_FILE, "w"), indent=2)
    return f"booked {item_id}, reference {ref}"


def search_travel_policy(question: str):
    """Search the travel knowledge base (visa, baggage, refunds, budget tips). Cites chunk ids."""
    if not isinstance(question, str) or not question.strip():
        return "error: 'question' must not be empty"
    if len(question) > 300:
        return "error: question too long (300 characters max)"
    try:
        from rag import get_kb
        hits = get_kb().search(question, k=3)
    except Exception as e:                           # missing index, missing model ...
        return f"error: knowledge base unavailable ({type(e).__name__}: {e})"
    if not hits:
        return "NOTHING FOUND in the travel knowledge base for that question."
    return "\n".join(f"[{h['id']}] (score {h['score']:.2f}) {h['text']}" for h in hits)


# ---------------------------------------------------------------- schemas
def _schema(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": required}}}


S = lambda d: {"type": "string", "description": d}
SCHEMAS = {
    "search_flights": _schema(
        "search_flights", "List return flights from Dubai to ONE destination on a date. "
        "Prices may be in AED, OMR or QAR - convert before adding.",
        {"destination": S("city, e.g. Muscat"), "date": S("departure date YYYY-MM-DD")},
        ["destination", "date"]),
    "search_hotels": _schema(
        "search_hotels", "List hotels in ONE city with the total price for the number of nights, "
        "in local currency.", {"city": S("city, e.g. Muscat"),
                               "nights": {"type": "integer", "description": "1-14"}}, ["city", "nights"]),
    "convert_currency": _schema(
        "convert_currency", "Convert an amount between AED, USD, OMR, QAR, BHD and SAR. Use it for "
        "EVERY price not already in AED, before comparing with the budget.",
        {"amount": {"type": "number"}, "from_currency": S("e.g. OMR"), "to_currency": S("default AED")},
        ["amount", "from_currency"]),
    "get_weather": _schema(
        "get_weather", "Forecast max temperature and chance of rain for a city on a date "
        "(at most 16 days ahead).", {"city": S("city"), "date": S("YYYY-MM-DD")}, ["city", "date"]),
    "book_item": _schema(
        "book_item", "Book ONE flight or hotel by its id. SPENDS MONEY and needs human approval. "
        "Only call it when the user explicitly asks to book a specific item.",
        {"item_id": S("e.g. FL-MCT-101 or HT-MCT-01")}, ["item_id"]),
    "search_travel_policy": _schema(
        "search_travel_policy", "Search the travel knowledge base: visas, baggage, cancellation "
        "and refund rules, budget tips. Not for prices or availability.",
        {"question": S("the question in plain words")}, ["question"]),
}

READ_TOOLS = [search_flights, search_hotels, convert_currency, get_weather, search_travel_policy]
