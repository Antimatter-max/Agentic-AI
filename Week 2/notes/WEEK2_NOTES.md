# Week 2 notes

## Design activity (Session 4): a schema on paper
Tool: `book_item` for my trip planner. Test: could someone write the function from
this description alone?

```json
{"type": "function", "function": {
  "name": "book_item",
  "description": "Book ONE flight or hotel the user has already approved, by its id from search_flights or search_hotels. Spends money. Never call it for an item the user has not explicitly approved.",
  "parameters": {"type": "object",
    "properties": {"item_id": {"type": "string", "description": "e.g. 'FL-DXB-MCT-0912' or 'HT-MCT-03'"}},
    "required": ["item_id"]}}}
```

## Research task (Session 5): Open-Meteo inputs
| API | Endpoint | Inputs I use | Other useful inputs |
|---|---|---|---|
| Geocoding | `geocoding-api.open-meteo.com/v1/search` | `name`, `count=1` | `language`, `countryCode` (narrows "Paris" to FR) |
| Forecast | `api.open-meteo.com/v1/forecast` | `latitude`, `longitude`, `current=temperature_2m` | `daily=precipitation_probability_max,temperature_2m_max`, `timezone`, `start_date`/`end_date`, `forecast_days` (up to 16) |
| Elevation | `api.open-meteo.com/v1/elevation` | `latitude`, `longitude` | comma-separated lists for many points at once |

No key is needed. An unknown place returns JSON with no `results` key (status 200),
which is why the tool checks the output instead of trusting the status code.

## Discussion (Session 5): one API, end to end
- **API:** Open-Meteo forecast (used for real in my capstone's `get_weather`).
- **Inputs:** city name -> coordinates -> date.
- **What can go wrong:** blank or made-up city, a date more than 16 days ahead,
  timeout, missing fields in the response.
- **Success looks like:** a temperature and a rain probability for the date.
- **Safe to call twice?** Yes, it only reads. `book_item` is the opposite: calling it
  twice books twice, which is why it is gated and journaled in the capstone.

## Things I changed beyond the TODOs
- `02` / `07`: invalid JSON arguments and wrong argument names come back as `error:`
  strings. The extended `failure_suite()` in `07` checks a bad payload type, a
  non-string city, an unknown tool and a wrong argument name.
- `04`: the agent loop passes only `city` to the tool, so a model that invents an
  extra argument cannot crash it.
- `06`: a webhook that answers with non-JSON still counts as accepted.

## Run status
Offline checks run here (validation paths, failure suite, the `ToolAgent` loop with a
scripted model giving 65). The live API runs need network access to Open-Meteo and Groq.
