# Data Model: Databricks Weather MCP Agent

Weather lookup results and location candidates are transient. The agent stores
only a concise interaction record in Lakebase so the separate dashboard can
review completed requests. The database retains every record from the previous
30 days plus the 50 newest records, even if some of those 50 are older than
30 days.

## Weather Request

Represents one user question interpreted by the agent.

| Field | Type | Constraints |
|---|---|---|
| `question` | string | Natural-language request; used to infer intent and extract the place phrase. |
| `intent` | enum | `current`, `forecast`, or `recommendation`. |
| `location_query` | string | Human-readable location phrase extracted from the current question; required before a location-specific call. |
| `days` | integer, optional | Forecast only; inclusive range 1–7. |
| `date` | ISO date string, optional | Recommendation only; must be within the supported forecast horizon in the location's local timezone. |

The agent may translate relative dates such as "tomorrow" into a calendar date.
If the place is missing or unclear, it asks the user before requesting weather.

## Location Candidate

Represents a possible geocoding match.

| Field | Type | Constraints |
|---|---|---|
| `name` | string | Provider's human-readable place name. |
| `country` | string | Country label or code used to distinguish matches. |
| `admin1` | string, optional | First-level administrative region, when available. |
| `population` | integer, optional | Provider-reported population used only to identify a clearly dominant same-name city. |
| `feature_code` | string, optional | Provider geographic feature class; a unique `PPLC` match identifies a national capital. |
| `latitude` | number | Valid geographic latitude, -90 through 90. |
| `longitude` | number | Valid geographic longitude, -180 through 180. |
| `timezone` | string, optional | Used to interpret forecast dates when returned. |

Zero candidates produces a not-found error. If multiple exact-name candidates
remain, select a clearly dominant canonical city when the user's stated country
or region and candidate details make it evident. A unique `PPLC` match or a
population at least 100,000 and ten times the second-largest may establish
dominance when that metadata is available. The selected region and country are
returned with the weather so the user can correct an automatic choice. When no
candidate is clearly dominant, return ambiguity details and ask the user to
choose.

## Resolved Location

A selected `Location Candidate` plus the original `location_query`. It is
ephemeral and scoped to one request unless the user explicitly refers to a
previously established location. The current question takes precedence over
conversation history.

## Current Weather

| Field | Type | Constraints |
|---|---|---|
| `observed_at` | ISO datetime string | Use the provider's time context. |
| `temperature_c` | number | Celsius. |
| `temperature_f` | number | Fahrenheit conversion of the same provider value. |
| `conditions` | string | Human-readable label derived from provider weather code. |
| `humidity_percent` | number | Relative humidity, 0–100. |
| `wind_speed_kmh` | number | Wind speed in kilometres per hour. |

Always return the resolved place alongside current conditions.

## Daily Forecast

One record per local calendar date in the requested 1–7 day range.

| Field | Type | Constraints |
|---|---|---|
| `date` | ISO date string | Local date for the resolved location. |
| `high_c`, `low_c` | number | Celsius. |
| `high_f`, `low_f` | number | Fahrenheit conversions of the same values. |
| `precipitation_probability_percent` | number | 0–100. |
| `conditions` | string | Human-readable label derived from provider weather code. |

## Weather Recommendation

One record for a resolved location and in-range forecast date.

| Field | Type | Constraints |
|---|---|---|
| `date` | ISO date string | Requested local forecast date. |
| `umbrella_recommended` | boolean | True when precipitation probability is greater than 40%. |
| `jacket_recommended` | boolean | True only when the day's low is below 15°C / 59°F and its high is at or below 23°C. |
| `evidence` | object | Contains precipitation probability, high/low temperatures in Celsius and Fahrenheit, and all thresholds used for each judgment. |
| `limitations` | list of strings | Notes missing or limited forecast evidence; empty when none. |

Recommendations are judgments, not observed weather. Missing forecast data
prevents that recommendation and must not be replaced with a guess. A low below
15°C / 59°F does not trigger jacket advice when the day's high exceeds 23°C;
the forecast range is still returned so the user can account for cool mornings
or evenings.

## MCP Error

| Field | Type | Constraints |
|---|---|---|
| `code` | enum | `invalid_input`, `location_not_found`, `ambiguous_location`, `geocoding_unavailable`, `weather_unavailable`, `date_out_of_range`, or `invalid_provider_response`. |
| `message` | string | User-safe explanation; no stack trace, credential, or raw provider payload. |
| `retryable` | boolean | Indicates whether retrying the same request may succeed. |
| `candidates` | list, optional | Disambiguating `Location Candidate` records for `ambiguous_location`. |

Errors must distinguish geocoding failures from weather-provider failures.

## Weather Interaction Record

One record is written by the agent after a weather interaction completes. It
captures enough information for the dashboard without persisting unrelated
conversation history.

| Field | Type | Constraints |
|---|---|---|
| `id` | UUID | Unique record identifier. |
| `created_at` | timestamp with timezone | UTC; determines newest-first ordering and retention. |
| `question` | string | User's weather question only; no conversation history. |
| `location_name` | string, nullable | Resolved display name when resolution succeeded. |
| `capabilities` | list of strings | Weather MCP tools called for the interaction. |
| `outcome` | enum | `success` or `failure`. |
| `answer` | string, nullable | Final answer or recommendation on success; user-safe failure summary otherwise. |
| `expires_at` | timestamp with timezone | Set to 30 days after creation; eligible for purge after expiry unless the record is among the 50 newest. |

Credentials, tokens, raw provider payloads, and unrelated chat messages MUST
NOT be stored. A daily cleanup MUST delete rows past `expires_at` except for
the 50 newest records; all records from the previous 30 days are retained.
If insertion fails, the agent still returns its weather answer and reports the
logging failure to application logs.
