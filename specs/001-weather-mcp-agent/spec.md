# Feature Specification: Databricks Weather MCP Agent

**Feature Branch**: `001-weather-mcp-agent`

**Created**: 2026-12-06

**Status**: Draft

**Input**: User description: "Build a learning-exercise weather MCP server and Databricks Agent Bricks agent using a free weather API. Expose current conditions, forecast, and derived weather recommendations, register the server as an external agent tool, deploy the MCP server and agent on Databricks, document setup and demonstrate at least three natural-language weather questions."

## Clarifications

### Session 2026-12-06

- Q: Which temperature units should weather results display? -> A: Both Celsius and Fahrenheit.
- Q: What should be the core forecast horizon? -> A: Up to 7 days.
- Q: What should the core derived recommendation cover? -> A: Umbrella and jacket recommendations combined.
- Q: Which temperature thresholds should govern jacket advice? -> A: Recommend a jacket when the daily low is below 15°C / 59°F and the daily high does not exceed 23°C.
- Q: Should place-name resolution be part of the weather-agent feature? -> A: Yes, as one integrated requirement.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ask for Current Weather (Priority: P1)

A learner or end user asks a natural-language question about the weather in a
specific location using its human-readable name. The agent identifies the place
in the question, resolves it to one geographic location, retrieves the current
conditions, and answers with the observed facts, units, and resolved place name.
The user does not need to provide coordinates.

**Why this priority**: Current conditions are the smallest end-to-end capability
and prove that the agent can discover, call, and present an external weather tool.

**Independent Test**: A caller asks for current weather in one resolved location
and receives temperature, conditions, humidity, and wind without manually
invoking provider APIs.

**Acceptance Scenarios**:

1. **Given** a question with one uniquely resolvable city, **When** the user
   asks for current weather, **Then** the agent resolves the city without
   requiring coordinates and reports temperature, conditions, humidity, wind,
   and the resolved place name.
2. **Given** a location is missing or has multiple comparable matches, **When**
   the user asks for current weather, **Then** the agent asks for a concise
   clarification before retrieving weather. A clearly dominant canonical city
   may be selected automatically, but the answer must identify its region and
   country so the user can correct it.
3. **Given** location lookup or the weather service is unavailable, **When** the
   user asks for current weather, **Then** the agent states which lookup failed
   instead of guessing.

---

### User Story 2 - Obtain a Multi-Day Forecast (Priority: P1)

A learner or end user asks what weather is expected over the next several days.
The agent retrieves a forecast and presents high and low temperatures,
precipitation chance, and conditions for each requested day.

**Why this priority**: Forecasts are required for travel and clothing decisions
and are the data basis for derived recommendations.

**Independent Test**: A caller asks for a forecast of a supported number of days
in a resolved location and receives one clearly labeled forecast entry per day.

**Acceptance Scenarios**:

1. **Given** a uniquely resolvable place name and a supported forecast length,
   **When** the user requests a forecast, **Then** the agent resolves the place
   without requiring coordinates and presents its name and daily high and low
   temperature in Celsius and Fahrenheit, precipitation chance, and conditions
   for each day from 1 through 7.
2. **Given** a forecast length outside the supported range of 1 through 7 days,
   **When** the user makes the request, **Then** the agent explains the supported range and asks
   for a valid number.

---

### User Story 3 - Receive a Derived Recommendation (Priority: P1)

A learner or end user asks a decision-oriented question such as whether to bring
an umbrella or jacket. The agent uses forecast data and applies explicit
recommendation rules, while distinguishing those judgments from raw
forecast facts.

**Why this priority**: Derived reasoning is the central "prediction" behavior
of the homework and demonstrates more than passthrough API data.

**Independent Test**: The caller supplies a resolved location and date, receives
both relevant forecast facts and a recommendation, and can trace the stated rule
used for the judgment.

**Acceptance Scenarios**:

1. **Given** forecast precipitation is above the documented threshold, **When**
   the user asks whether to bring an umbrella, **Then** the agent recommends an
   umbrella and identifies the threshold and precipitation value used.
2. **Given** forecast precipitation is at or below the threshold, **When** the
   user asks whether to bring an umbrella, **Then** the agent explains that an
   umbrella is not strongly indicated by the available forecast.
3. **Given** a date outside the available forecast horizon, **When** the user
   asks for a recommendation, **Then** the agent says it cannot make that
   forecast-based judgment instead of guessing.
4. **Given** the daily forecast low is below 15°C / 59°F and the daily high is
   at or below 23°C, **When** the user asks whether to bring a jacket, **Then**
   the agent recommends a jacket and identifies both temperature limits and
   forecast values used.
5. **Given** the daily low is at or above 15°C / 59°F or the daily high exceeds
   23°C, **When** the user asks whether to bring a jacket, **Then** the agent
   does not recommend a jacket and explains which condition prevented the
   recommendation; when the high exceeds 23°C, it still presents the forecast
   range so the user can judge cool mornings or evenings.
6. **Given** the recommendation question omits a location or names multiple
   comparable places, **When** the user asks for advice, **Then** the agent
   clarifies the place before returning a location-specific recommendation.
   When a clearly dominant canonical city is selected automatically, the agent
   identifies its region and country in the answer.

---

### User Story 4 - Deploy and Demonstrate the Agent (Priority: P2)

A learner deploys the weather tools and agent in Databricks, registers the tool
service by configuring the deployed MCP App's `/mcp` URL directly as an
external MCP tool, and records successful natural-language examples, including
tool calls and final answers. Unity Gateway registration is not required.

**Why this priority**: Deployment and a clear demonstration satisfy the learning
exercise's integration and submission goals.

**Independent Test**: A reviewer follows the submission documentation, starts
the deployed agent, and obtains successful answers for at least three distinct
natural-language questions.

**Acceptance Scenarios**:

1. **Given** the MCP service is deployed and the agent service principal has
   `CAN USE` permission on the App, **When** the agent receives a supported
   weather question, **Then** the agent configured with the App's `/mcp` URL
   directly discovers and calls the appropriate weather capability without
   Unity Gateway registration.
2. **Given** setup information and the service URL, **When** a reviewer follows
   the README, **Then** the reviewer can identify deployment steps and rerun
   the demonstrated agent questions.
3. **Given** at least three demonstrations are complete, **When** the submission
   is reviewed, **Then** each demonstration shows the question, tool call, and
   final answer.

---

### User Story 5 - Review Recent Weather Interactions (Priority: P2)

A learner deploys a separate dashboard that lists recent agent weather questions,
tool activity, and answers or recommendations so the learner and reviewer can
inspect the exercise's usage.

**Why this priority**: Reviewing actual tool use and resulting weather judgments
is part of the requested learning deliverable. The MCP and agent remain the
highest-priority path; dashboard logging failures must not suppress weather
answers.

**Independent Test**: Complete an agent weather query and verify that the
dashboard displays its question, resolved place, tool activity, outcome, and
timestamp.

**Acceptance Scenarios**:

1. **Given** an agent weather interaction completes, **When** the learner opens
   or refreshes the dashboard, **Then** the interaction appears with its
   timestamp, question, resolved place, tool activity, and final answer,
   recommendation, or failure outcome.
2. **Given** multiple interactions are recorded, **When** the dashboard loads,
   **Then** it shows up to the 50 most recent interactions in newest-first
   order.
3. **Given** an interaction completes, **When** the learner selects the
   dashboard's refresh button, **Then** the latest interaction records are
   loaded from shared storage.
4. **Given** there are no recorded interactions, **When** the dashboard loads,
   **Then** it shows a clear empty state rather than a blank or error page.
5. **Given** interaction storage is unavailable, **When** the weather agent
   answers a question, **Then** the weather answer is still returned and the
   dashboard reports that its records could not be loaded or saved.
6. **Given** interaction records exist, **When** the daily retention cleanup
   runs, **Then** all records from the previous 30 days and the 50 newest
   records are retained, and records older than 30 days outside the newest 50
   are removed.

---

### Edge Cases

- How does the system handle a missing, misspelled, unknown, or non-physical
  location?
- How does the system distinguish duplicate or ambiguous city names in
  different regions, and what if several places are named in one question?
- How does the system handle a place lookup service outage, no matching
  candidates, or a match without usable coordinates?
- When may a location from conversation history be reused, and what if the
  current question may refer to a different place?
- How does the system handle an unavailable weather provider, timeout, or
  malformed provider response?
- How does the system handle a location with no future forecast data?
- How does the system handle unsupported units or an invalid date format?
- How does the system prevent a provider or location failure from appearing as
  successful weather data?
- How does the system ensure a recommendation rule is explainable and never
  presented as measured weather?

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST expose a callable capability that returns current
  temperature in both Celsius and Fahrenheit, conditions, humidity, and wind for
  a resolved location.
- **FR-002**: The system MUST expose a callable capability that returns forecast
  high and low temperature in both Celsius and Fahrenheit, precipitation chance,
  and conditions for each day requested within the supported range of 1 through
  7 days.
- **FR-003**: The system MUST expose a callable capability that derives a
  judgment from forecast data and explains the rules used: recommend an umbrella
  when precipitation chance is above 40 percent, and recommend a jacket when the
  daily low is below 15°C / 59°F only when the daily high does not exceed 23°C.
  If the daily high exceeds 23°C, the system MUST NOT recommend a jacket even
  when the low is below 15°C / 59°F.
- **FR-004**: The system MUST identify the human-readable place in a
  natural-language weather question and resolve it to one geographic location,
  including a displayable place name and coordinates, before retrieving
  location-specific weather. Users MUST NOT be required to provide coordinates.
- **FR-005**: The system MUST return clean, documented outcomes that distinguish
  successful weather data, validation failures, provider failures, and unsupported
  requests.
- **FR-006**: The system MUST keep provider communication and response parsing
  separate from tool-facing interaction logic.
- **FR-007**: The agent MUST use live retrieved weather data for answers and MUST
  state that data is unavailable rather than inventing it when retrieval fails.
- **FR-008**: The agent MUST use a specific system prompt that defines which
  weather capability to use for each question type and prevents unsupported
  guesses.
- **FR-009**: The agent MUST connect directly to the deployed MCP App's `/mcp`
  URL as an external MCP tool. Unity Gateway registration of the App-hosted
  MCP service MUST NOT be a prerequisite.
- **FR-010**: The submitted project MUST include setup documentation listing the
  MCP tools, architecture, provider choice, authentication approach, and
  deployment steps.
- **FR-011**: The submission MUST include at least three demonstrations of
  natural-language questions, their tool calls, and final answers.
- **FR-012**: The system MUST not commit credentials or expose secrets in source,
  setup examples, logs, or responses.
- **FR-013**: The dashboard MUST be implemented as a separate Databricks App
  using Python and Jinja.
- **FR-014**: Stretch capabilities, if added, MUST preserve the three required
  weather capabilities and MUST not reduce their reliability.
- **FR-015**: When no place is stated, the system MUST ask the user which
  location they mean before attempting a location-specific lookup.
- **FR-016**: When multiple plausible places match, the system MUST select a
  clearly dominant canonical city when the user's stated country or region and
  the candidate details make the intended major city clear; the answer MUST
  identify its region and country so the user can correct it. Provider
  population and feature-code metadata SHOULD be used when available. When no
  match is clearly dominant, the system MUST present distinguishing details and
  ask the user to choose before retrieving weather or returning a
  recommendation.
- **FR-017**: When no place can be resolved or location lookup fails, the system
  MUST explain the location-resolution issue and MUST NOT invent coordinates
  or present weather as if the location were resolved.
- **FR-018**: Location resolution MUST be applied consistently to current
  conditions, forecasts, and recommendations. The place in the current question
  is authoritative unless the user explicitly refers to a previously
  established place.
- **FR-019**: Location lookup failures MUST be communicated distinctly from
  weather-provider failures.
- **FR-020**: For each completed weather-agent interaction, the system MUST
  persist a concise record containing the user's weather question, resolved
  place when available, weather capability used, final answer or
  recommendation, outcome, and timestamp.
- **FR-021**: The dashboard MUST display up to the 50 most recent interaction
  records in reverse chronological order and MUST provide a user-triggered
  refresh button.
- **FR-022**: The dashboard MUST provide clear loading, empty, and storage-error
  states.
- **FR-023**: Dashboard access MUST be restricted to authorized Databricks
  workspace users.
- **FR-024**: The database MUST retain all interaction records from the
  previous 30 days and at least the 50 newest records. A daily cleanup MUST
  remove records older than 30 days that are outside the 50 newest records.
- **FR-025**: Interaction records MUST NOT contain credentials, authentication
  tokens, or unrelated conversation history.
- **FR-026**: Failure to save a dashboard interaction MUST NOT suppress a
  successful weather answer; the logging failure MUST be reported through
  dashboard status or application logs.

### Key Entities

- **Location**: A city, postal code, or coordinate supplied or resolved for a
  weather query; includes a display name and resolved coordinates. A city name
  is the primary user input, and coordinates are not required from the user.
- **Location Candidate**: A possible match for a place name, with identifying
  context such as region or country to distinguish it from other matches.
- **Current Weather**: The observed or latest available temperature, conditions,
  humidity, and wind for a location.
- **Daily Forecast**: A dated forecast entry containing high and low
  temperature, precipitation chance, and conditions.
- **Weather Recommendation**: A derived judgment based on forecast data,
  including the applicable date, threshold rule, supporting facts, and
  confidence or limitation.
- **Agent Demonstration**: A recorded natural-language question, tool call,
  final answer, and optional screenshot or text evidence.
- **Weather Interaction Record**: A timestamped, privacy-limited record of a
  weather question, resolved place when available, capability used, and final
  answer or failure outcome, retained for dashboard review.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A reviewer can complete an end-to-end current-weather request and
  receive a result or a clear service/validation error in under 30 seconds.
- **SC-002**: The MCP service exposes all three required capabilities and each
  can complete successfully against at least one resolved location.
- **SC-003**: Invalid locations and provider failures produce clear user-visible
  outcomes rather than stack traces or fabricated weather data in 100 percent
  of tested cases.
- **SC-004**: The agent answers at least three distinct natural-language
  weather questions using live tool calls, with each demonstration retained in
  the submission.
- **SC-005**: The recommendation can be traced to a documented rule and matching
  forecast value in 100 percent of successful recommendation cases.
- **SC-006**: A reviewer can find the tools, setup steps, provider/authentication
  choice, architecture, and demonstrations in the submission documentation.
- **SC-007**: A reviewer can inspect at least three recent weather interactions
  in the dashboard, including each question, tool use, and final answer or
  recommendation.
- **SC-008**: In all tested weather questions containing a unique supported
  place name, users receive weather for the intended place without entering
  coordinates, and the response identifies that place.
- **SC-009**: In all tested cases with a missing place or multiple comparable
  location matches, the system asks for clarification before returning
  location-specific weather or advice. When it selects a dominant match, it
  identifies the selected region and country in the response.
- **SC-010**: In all tested location lookup failures, the system identifies the
  location-resolution problem and returns no fabricated weather result.
- **SC-011**: Place-resolution behavior is consistent across current weather,
  forecasts, and recommendations.
- **SC-012**: After a learner selects refresh, the dashboard displays the latest
  50 records in newest-first order.
- **SC-013**: Weather answers remain available when dashboard storage is
  unavailable, and the dashboard exposes a clear storage error state.
- **SC-014**: After daily cleanup, all records from the previous 30 days and
  the 50 newest records remain in the database; records older than 30 days
  outside the 50 newest are removed.

## Assumptions

- Open-Meteo is the selected free weather provider and requires no user-facing
  account or API key for the documented base capabilities.
- City or town names in natural-language questions are the primary location
  format. The system resolves them to geographic coordinates; users are not
  required to provide coordinates. Postal codes or coordinates may be supported
  as additional inputs.
- Open-Meteo's free location lookup is the default source for resolving
  human-readable place names to coordinates, consistent with the project
  provider choice.
- A place from conversation history is reused only when the current request
  explicitly relies on that established place; otherwise, the current question
  must identify its own location.
- A 40 percent precipitation threshold is the umbrella recommendation rule.
  Jacket advice requires a daily low below 15°C / 59°F and a daily high at or
  below 23°C. These rules remain part of the specification until amended.
- The requested forecast date or day count will normally fall within the
  provider's available public horizon of 1 through 7 days for the core workflow.
- The final submission MUST deploy the MCP service and agent in Databricks, with
  the agent configured to use the deployed MCP service as an external tool.
  Running the service locally is for development and smoke validation; local
  execution alone does not satisfy the deployment requirement.
- An automated test suite is not required for the initial learning submission.
  Before submission, each implemented MCP capability MUST be manually or
  scriptedly smoke-checked for at least one successful interaction and one
  relevant failure case. The README or demonstration notes MUST record the
  repeatable steps and expected outcomes; this does not require CI or a test
  framework.
- Lakebase is the shared durable store for the separately deployed agent and
  dashboard applications. The dashboard displays at most the 50 newest records
  after initial load or when the learner selects Refresh; it does not poll.
  The database retains every record from the previous 30 days plus the 50
  newest records, even if some of those 50 are older than 30 days. A daily
  cleanup removes records older than 30 days only when they are outside the
  newest 50.
