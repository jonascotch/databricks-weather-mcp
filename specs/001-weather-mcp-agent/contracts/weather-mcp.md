# Weather MCP Tool Contract

The MCP service uses Streamable HTTP at `/mcp`. All tools accept human-readable
location text; callers are not asked to provide coordinates. The agent extracts
the place and weather intent from the natural-language question. The broker
resolves the place before any weather request.

## Common Result Contract

Every tool returns a JSON-compatible dictionary.

Successful result:

```json
{
  "ok": true,
  "location": {
    "name": "Chicago",
    "admin1": "Illinois",
    "country": "United States",
    "latitude": 41.88,
    "longitude": -87.63,
    "timezone": "America/Chicago"
  }
}
```

Error result:

```json
{
  "ok": false,
  "error": {
    "code": "ambiguous_location",
    "message": "More than one place matches. Please specify a region or country.",
    "retryable": false,
    "candidates": [
      {
        "name": "Portland",
        "admin1": "Oregon",
        "country": "United States",
        "latitude": 45.5152,
        "longitude": -122.6784
      },
      {
        "name": "Portland",
        "admin1": "Maine",
        "country": "United States",
        "latitude": 43.6591,
        "longitude": -70.2568
      }
    ]
  }
}
```

Do not include stack traces, credentials, or raw provider responses. The agent
must treat `ok: false` as failure, ask for user clarification for missing or
ambiguous places, and never produce a weather answer from an error result.
For multiple exact-name candidates, a clearly dominant canonical city may be
selected when the user's stated country or region and candidate details make
the intended major city evident. A unique primary capital (`feature_code`
`PPLC`) or a population-dominant city may establish this when provider metadata
is available. A successful result always includes the selected region and
country; otherwise the broker returns `ambiguous_location`.
Ambiguous candidate objects include optional `population` and `feature_code`
fields when Open-Meteo provides them.

## Tools

### `get_current_weather(location: str)`

- `location`: City, town, or other supported human-readable place phrase.
- Success adds:

```json
{
  "observed_at": "2026-12-06T12:00:00",
  "temperature_c": 8.0,
  "temperature_f": 46.4,
  "conditions": "Light rain",
  "humidity_percent": 75,
  "wind_speed_kmh": 13.0
}
```

### `get_forecast(location: str, days: int)`

- `location`: Human-readable place phrase.
- `days`: Integer from 1 through 7 inclusive.
- Success adds a `forecast` list with one record per requested local date:

```json
{
  "forecast": [
    {
      "date": "2026-12-07",
      "high_c": 10.0,
      "high_f": 50.0,
      "low_c": 3.0,
      "low_f": 37.4,
      "precipitation_probability_percent": 55,
      "conditions": "Rain"
    }
  ]
}
```

Invalid day counts return `invalid_input`. Provider data that does not cover the
requested period returns an explicit unsupported or date-range error, not a
shortened success response.

### `get_travel_recommendation(location: str, date: str)`

- `location`: Human-readable place phrase.
- `date`: Local forecast date in `YYYY-MM-DD` format and within the supported
  forecast horizon.
- Success adds:

```json
{
  "date": "2026-12-07",
  "umbrella_recommended": true,
  "jacket_recommended": true,
  "evidence": {
    "precipitation_probability_percent": 55,
    "umbrella_threshold_percent": 40,
    "high_temperature_c": 10.0,
    "high_temperature_f": 50.0,
    "low_temperature_c": 3.0,
    "low_temperature_f": 37.4,
    "jacket_threshold_c": 15.0,
    "jacket_threshold_f": 59.0,
    "jacket_max_high_c": 23.0,
    "jacket_max_high_f": 73.4
  },
  "limitations": []
}
```

The umbrella decision is true only above 40% precipitation probability. The
jacket decision is true only when the day's low is below 15°C / 59°F and its
high is at or below 23°C. Return both temperatures and both jacket thresholds
so the agent can explain its judgment. If the high exceeds 23°C, do not
recommend a jacket even when the low is below 15°C / 59°F; report the
temperature range as context. Malformed or impossible calendar dates return
`invalid_input`; a valid date outside the available forecast range returns
`date_out_of_range` with the available local-date range.

## Agent Behavior Contract

- Use current weather for present-condition questions, forecast for multi-day
  questions, and recommendation for umbrella/jacket advice.
- Extract a place from the current question. Do not reuse a prior place unless
  the user explicitly refers to it.
- If a tool reports a missing location, ask a concise clarification before
  calling it. For ambiguous candidates, select and retry with a clearly
  dominant canonical city when the user's stated country or region makes it
  evident; identify the selected region and country in the answer. Ask the user
  only when candidates remain comparable or the intended place is uncertain.
- If geocoding or weather retrieval fails, state which failed and do not invent
  data or continue to a recommendation.
- Distinguish forecast facts from recommendation judgments and explain the
  threshold used.

## Dashboard HTTP Contract

The dashboard is a separate, read-only Python/Jinja Databricks App. Workspace
authentication restricts access to authorized users. Its page has a refresh
button; the page performs no automatic polling.

### `GET /`

Returns the dashboard page with a clear initial/loading state, an empty state
when no interaction records exist, and a visible storage-error state if the
records cannot be loaded.

### `GET /api/interactions`

Loads the latest 50 records from Lakebase in reverse chronological order. The
route is called on initial page load and when the user selects Refresh.

Success response:

```json
{
  "ok": true,
  "interactions": [
    {
      "id": "09f4b4d7-23e8-47d7-ae38-0a6dbe711c01",
      "created_at": "2026-12-06T12:00:00Z",
      "question": "Will it rain in Chicago tomorrow?",
      "location_name": "Chicago, Illinois, United States",
      "capabilities": ["get_travel_recommendation"],
      "outcome": "success",
      "answer": "Bring an umbrella; precipitation chance is 55%."
    }
  ]
}
```

Return an appropriate non-success HTTP status and a user-safe JSON error when
Lakebase is unavailable. The dashboard must show that error without exposing
connection details or credentials. An empty list is a successful response and
renders the explicit empty state. The API never accepts write requests.

### Interaction persistence

After a completed weather response, the agent writes the record described in
[data-model.md](../data-model.md). A failed insert is logged and does not change
the weather answer returned to the user. The daily cleanup retains all records
from the previous 30 days and the 50 newest records, and purges records older
than 30 days that are outside the 50 newest. The dashboard reads the newest 50
records, including older records retained to satisfy the minimum.
