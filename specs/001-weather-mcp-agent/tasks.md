# Tasks: Databricks Weather MCP Agent

**Input**: Design documents from `specs/001-weather-mcp-agent/`

**Prerequisites**: `plan.md`, `spec.md`; supporting details in `research.md`,
`data-model.md`, `contracts/weather-mcp.md`, and `quickstart.md`.

**Tests**: Automated tests are not required by the specification. Repeatable
manual or scripted smoke checks for a successful and a relevant failure case
for each MCP capability are required.

**Organization**: Tasks are grouped by user story. Shared location resolution,
the MCP server, and the Agent Bricks connection are established before story
work begins. At the end of every user story, run its Independent Test, report
the outcome and working prototype state, and pause for user review before
starting the next story.

## Phase 1: Setup

**Purpose**: Create the three separately deployable project areas and their
initial runtime manifests.

- [X] T001 [P] Create `mcp_server/requirements.txt` and `mcp_server/app.yaml` for the FastMCP Streamable HTTP Databricks App.
- [X] T002 [P] Scaffold the Agent Bricks CLI LangGraph project under `agent/`, including `agent/pyproject.toml`, `agent/agent.toml`, and the generated `agent/agent/` package.
- [X] T003 [P] Create the dashboard App manifests in `dashboard/requirements.txt` and `dashboard/app.yaml`.

## Phase 2: Foundational

**Purpose**: Establish location resolution, consistent tool results, and the
agent-to-MCP connection required by all three weather capabilities.

- [X] T004 [P] Implement Open-Meteo geocoding, candidate selection, resolved-location values, and normalized location/provider errors in `mcp_server/weather_broker.py`.
  - User-directed refinement (2026-12-08): Select a clearly dominant same-name city using provider metadata and identify its region/country in the answer; retain clarification when candidates are comparable. The rule and Berlin regression case are documented in the feature artifacts and tests.
- [X] T005 Create the shared FastMCP server entry point and Streamable HTTP configuration in `mcp_server/weather_mcp_server.py` after T004.
- [X] T006 [P] Configure `agent/agent/mcps.py` to read the MCP App URL from a runtime setting and use the documented Databricks OAuth integration; populate the deployed URL after US1 deploys the MCP App.

**Checkpoint**: The MCP server starts, the agent connection is configured with
a runtime URL setting, and location resolution and error results have a shared
contract. Weather-tool discovery is verified after US1 adds the first tool.

## Phase 3: User Story 1 - Ask for Current Weather (Priority: P1)

**Goal**: Resolve a human-readable place and return current conditions with
temperature, conditions, humidity, wind, and the resolved place.

**Independent Test**: Ask for current weather in a uniquely resolved place and
verify all required values; then verify a missing/ambiguous location and a
weather-provider failure return clear outcomes without fabricated data.

- [X] T007 [US1] Implement current-conditions retrieval and normalization in `mcp_server/weather_broker.py`, including Celsius/Fahrenheit, conditions, humidity (0-100), and wind speed in km/h.
- [X] T008 [US1] Expose `get_current_weather(location: str)` with documented arguments, returns, and error behavior in `mcp_server/weather_mcp_server.py`.
- [X] T009 [US1] Route current-weather questions to the MCP tool and present its resolved location and provider facts without guessing in `agent/agent/agent.py`.
- [X] T010 [US1] Deploy the current MCP App using `mcp_server/app.yaml`, configure its `/mcp` URL in the runtime setting read by `agent/agent/mcps.py`, grant the Agent Bricks service principal `CAN USE` through Databricks App permissions, deploy the agent, and verify a current-weather request through Databricks.
  - User-reported deployed-agent verification (2026-12-08): The current-weather demonstration in `docs/demonstrations.md` succeeded through the deployed agent. `agent/app.yaml` contains the MCP `/mcp` URL, and the successful call confirms effective MCP access.

**Checkpoint**: Run the US1 Independent Test, report results, and pause for
review before starting US2.

## Phase 4: User Story 2 - Obtain a Multi-Day Forecast (Priority: P1)

**Goal**: Return one local-date forecast entry per requested day, for a
1-through-7-day request.

**Independent Test**: Request a supported forecast length in a uniquely
resolved place and verify one complete entry per day; verify an out-of-range
day count is rejected with a clear explanation.

- [X] T011 [US2] Implement daily forecast retrieval and normalization in `mcp_server/weather_broker.py`, including local dates, high/low in Celsius and Fahrenheit, precipitation probability (0-100), and conditions.
- [X] T012 [US2] Expose `get_forecast(location: str, days: int)` and reject day counts outside the inclusive 1-7 range in `mcp_server/weather_mcp_server.py`.
- [X] T013 [US2] Route multi-day forecast questions to `get_forecast` and present every requested date with its location and normalized values in `agent/agent/agent.py`.
- [ ] T014 [US2] Redeploy the updated MCP App and Agent Bricks agent using `mcp_server/app.yaml`; keep the App's `/mcp` URL in the runtime setting read by `agent/agent/mcps.py`, grant `CAN USE` separately through Databricks App permissions, and verify a multi-day forecast and invalid day count through Databricks.
  - Reported progress (2026-12-08): A forecast for Porto and a seven-day Berlin forecast were tested in Databricks AI Playground; the user reports that location clarification and forecast answers were correct. A 10-day request was rejected with the supported range of 1 through 7 days. At that time, Agent Runtime deployment and service-principal permission were unconfirmed.
  - User-reported final verification (2026-12-13): Deployment, MCP access, a multi-day forecast, and invalid day-count handling passed. Current Databricks run output or a transcript has not been attached to the project; keep this task open until that evidence is recorded.
  - Local HTTP smoke (2026-12-13): A live three-day Wellington forecast succeeded and an eight-day request returned `invalid_input`; this does not replace the required Databricks Agent Runtime verification.

**Checkpoint**: Run the US2 Independent Test, report results, and pause for
review before starting US3.

## Phase 5: User Story 3 - Receive a Derived Recommendation (Priority: P1)

**Goal**: Derive umbrella and jacket recommendations from the relevant
forecast date and explain the evidence and thresholds.

**Independent Test**: Verify the recommendation reports its supporting forecast
values and applies umbrella probability strictly above 40% and recommends a
jacket only when the daily low is below 15°C / 59°F and the daily high is at
or below 23°C; verify unsupported dates do not produce a guess.

- [X] T015 [US3] Implement recommendation derivation in `mcp_server/weather_broker.py`: umbrella is recommended when precipitation probability is greater than 40%, and a jacket only when the day's low is below 15°C / 59°F and its high is at or below 23°C; return both temperatures, thresholds, evidence, and limitations.
- [X] T016 [US3] Expose `get_travel_recommendation(location: str, date: str)` with the documented date validation and recommendation response in `mcp_server/weather_mcp_server.py`.
- [X] T017 [US3] Route umbrella/jacket questions to the recommendation tool and distinguish forecast facts from judgments in `agent/agent/agent.py`.
- [ ] T018 [US3] Redeploy the updated MCP App and Agent Bricks agent using `mcp_server/app.yaml`; keep the App's `/mcp` URL in the runtime setting read by `agent/agent/mcps.py`, grant `CAN USE` separately through Databricks App permissions, and verify umbrella recommendations, the jacket case (low <15°C and high <=23°C), and the no-jacket case (high >23°C despite a low below 15°C) with evidence through Databricks.
  - Local verification (2026-12-08): All three MCP tools were discovered by FastMCP and the Agent Bricks MCP 1.x client; a live Open-Meteo recommendation succeeded over Streamable HTTP. Malformed and out-of-range dates returned `invalid_input` and `date_out_of_range`. Broker tests cover umbrella and jacket thresholds. At that time, final deployed verification was pending.
  - User-reported final verification (2026-12-13): Deployment, MCP access, umbrella advice, the jacket-positive case, and the high-above-23°C no-jacket case passed. Current Databricks run output or a transcript has not been attached to the project; keep this task open until that evidence is recorded.
  - Local HTTP smoke (2026-12-13): A live Wellington recommendation succeeded with forecast evidence and a malformed date returned `invalid_input`; deployed-agent recommendation cases were pending at that time.

**Checkpoint**: Run the US3 Independent Test, report results, and pause for
review before starting US4.

## Phase 6: User Story 4 - Deploy and Demonstrate the Agent (Priority: P2)

**Goal**: Finalize the incrementally deployed MCP App and Agent Bricks agent,
and document three real demonstrations.

**Independent Test**: A reviewer follows `README.md` to invoke the deployed
agent and finds at least three examples containing the question, tool call, and
final answer.

- [X] T019 [P] [US4] Write `docs/agent-system-prompt.md` with tool-selection order, missing/ambiguous-location clarification, and FR-018 precedence: use a place named in the current question over conversation history, and reuse a prior place only when the user explicitly refers to it; include umbrella/jacket thresholds and instructions to report retrieval failures rather than invent weather.
- [X] T020 [P] [US4] Document setup, architecture, Open-Meteo attribution, Databricks authentication, and deployment steps in `README.md` and `specs/001-weather-mcp-agent/quickstart.md`.
- [X] T021 [US4] Verify the final integrated MCP App and Agent Bricks deployment using `mcp_server/app.yaml` and `agent/agent/mcps.py`; confirm the direct MCP App `/mcp` URL is configured and the deployed agent service principal has `CAN USE` through Databricks App permissions.
  - User-reported deployed-agent verification (2026-12-08): `agent/app.yaml` points to the MCP App `/mcp` URL, and all three successful calls in `docs/demonstrations.md` confirm effective MCP access from the deployed agent.
- [X] T022 [US4] Run three distinct natural-language questions against the deployed agent and record each question, actual tool call, and final answer in `docs/demonstrations.md`.
  - User-reported deployed-agent demonstrations (2026-12-08): Recorded current weather, a three-day forecast, and an umbrella/jacket recommendation with actual tool arguments, results, and final answers.

**Checkpoint**: Verify the deployed-agent Independent Test, report the three
demonstrations, and pause for review before starting US5.

## Phase 7: User Story 5 - Review Recent Weather Interactions (Priority: P2)

**Goal**: Persist only completed weather interaction summaries in Lakebase and
display the latest 50 through a separate, read-only Python/Jinja Databricks App
with a user-triggered refresh button.

**Independent Test**: After T026 is integrated and T033 redeploys the updated
agent and dashboard, generate at least three new weather interactions. Open the
dashboard and select Refresh; verify all three appear with their question, tool
activity, and final outcome. Also verify newest-first results, the 50-record
limit, loading, empty, and storage-error states; verify retention of all records
from the previous 30 days plus the 50 newest, and that failed logging does not
suppress a weather answer.

- [X] T023 [US5] Create the single `weather_interactions` table in `dashboard/sql/init.sql`. Persist only the Weather Interaction Record fields: `id` is a UUID unique record identifier; `created_at` is UTC and determines newest-first ordering and retention; `question` is a concise weather-question representation with unrelated personal details redacted and no conversation history; `location_name` is nullable and contains the resolved display name when resolution succeeded; `capabilities` is a list of MCP tool names called; `outcome` is `success` or `failure`; `answer` is nullable and contains the final answer/recommendation or a user-safe failure summary; `expires_at` is set to 30 days after creation. Do not create persistent forecast or recommendation tables.
  - Implemented `dashboard/sql/init.sql` with one interaction table, constrained outcomes, UUID IDs, UTC timestamps, and a trigger that derives expiry from `created_at`.
  - Applied and verified (2026-12-13): `init.sql` is applied on the Lakebase `databricks-vector-weather-retrieval-system` project, production branch, database `databricks_postgres`, by owner `joaopbpires@gmail.com`; `public.weather_interactions`, the `set_weather_interaction_expiry` function/trigger, and the `created_at DESC` index are confirmed present.
- [X] T024 [US5] Before implementing the writer, add the Lakebase database as a resource to the deployed Agent Runtime app; configure its non-secret `LAKEBASE_ENDPOINT` identifier; verify the app service principal, injected `PG*` settings, and SSL connection using a short-lived credential from the authenticated AgentKit workspace client. If the direct Postgres path is unavailable, update the plan and contract to use the documented Lakebase Data API with AgentKit authorization headers and verify that path before coding. After verifying the supported path, apply `dashboard/sql/init.sql` using an authorized setup/owner identity, confirm the table/schema exist, and grant the agent role only schema `USAGE`, table `INSERT`, and database `CONNECT`. Verify that database-level `CREATE` is revoked and remains revoked after redeployment. Defer the dashboard role's `SELECT` grant until T033 creates that app identity.
  - Lakebase verification (2026-12-13): Resource `database` (postgres, `CAN_CONNECT_AND_CREATE`, branch and database of the `databricks-vector-weather-retrieval-system` production branch) is bound to app `agent-bricks-weather-mcp` and mirrored in `agent/app.yaml` with non-secret `LAKEBASE_ENDPOINT=projects/databricks-vector-weather-retrieval-system/branches/production/endpoints/primary`; deployments `01f1f6ec64ac150c8a872a1fdf85ec8a` and `01f1f6ed334b18a4827cc1172b623b81` succeeded and the app is RUNNING. App SP `4e21b24e-def4-4d61-bd6e-b0cb0561c940` maps to a Postgres role of the same name (resource role `dbrx-apps-4e21b24e-...`) and supplies `PGUSER`, with `PGHOST` `ep-summer-meadow-d8cz8qmj.database.us-east-2.cloud.databricks.com`, `PGDATABASE` `databricks_postgres`, `PGPORT` 5432, `PGSSLMODE` `require`. The direct Postgres path was verified with a short-lived OAuth credential from `WorkspaceClient.postgres.generate_database_credential` over TLS 1.3, so the Data API fallback is not needed and the plan/contract stay unchanged. Grants (user-confirmed): schema `USAGE` + table `INSERT` only for the agent role; no SELECT/UPDATE/DELETE, and no sequence grant is needed (`id` defaults to `gen_random_uuid()`). The database-level `CREATE` grant was revoked from the agent role; `CONNECT` and `INSERT` were retained and the revocation survived a full redeploy, so it can be revoked safely.   The dashboard `SELECT` grant was pending until the dashboard App and its service principal existed; its deployment-time grant and read verification are recorded in T033.
- [X] T025 [US5] Implement best-effort insertion in `agent/agent/interaction_store.py` and declare the required Postgres dependency in `agent/pyproject.toml`, using the verified connection path and the `weather_interactions` schema.
- [X] T026 [US5] Integrate `agent/agent/interaction_store.py` into `agent/agent/agent.py` so each completed weather interaction records its minimized question, resolved place when available, MCP capabilities, outcome, weather-related final answer or user-safe failure summary, and timestamps; redact unrelated personal details from persisted text, and ensure a storage failure is logged without exposing credentials or suppressing the weather answer.
- [X] T027 [P] [US5] Implement read-only Lakebase queries in `dashboard/lakebase.py` that return the 50 newest retained records in newest-first order, including records older than 30 days when they are among the 50 newest.
- [X] T028 [P] [US5] Implement a cleanup routine in `dashboard/cleanup.py` that deletes records past `expires_at` only when they are outside the 50 newest, and configure a daily Databricks Workflow to run it.
- [X] T029 [P] [US5] Implement the dashboard page and `GET /api/interactions` endpoint in `dashboard/app.py`, including safe storage errors and authorized Databricks workspace access.
- [X] T030 [P] [US5] Implement the dashboard UI in `dashboard/templates/index.html` with a manual Refresh button, loading/empty/error states, and no automatic polling.
- [X] T031 [US5] Document applying `dashboard/sql/init.sql` after the verified Lakebase connection, attaching Lakebase as a resource to the Agent Runtime and dashboard Apps, setting the non-secret `LAKEBASE_ENDPOINT` identifier, OAuth credential generation, least-privilege agent/dashboard/cleanup-job permissions, daily cleanup setup, dashboard deployment, retention behavior, privacy minimization, and refresh verification in `specs/001-weather-mcp-agent/quickstart.md`.

## Phase 8: Polish and Cross-Cutting Validation

**Purpose**: Verify the required behaviors and keep the final setup repeatable.

- [ ] T032 Run Python syntax validation, MCP tool discovery, and the `specs/001-weather-mcp-agent/quickstart.md` smoke scenarios for success and relevant failure cases for all three weather tools. Verify place precedence across current weather, forecast, and recommendation: a place in the current question overrides conversation history, while an explicit reference may reuse the established place. Time one current-weather request from submission through answer or clear failure, record the elapsed time in seconds, and verify it is under 30 seconds.
  - Reported progress (2026-12-08): Current weather for Porto was reported to take 13 seconds, with a location clarification. This result is recorded in `quickstart.md`; recommendation and cross-tool place-precedence scenarios were untested at that time.
  - User-reported final verification (2026-12-13): Python syntax validation, MCP tool discovery, all success/failure smoke scenarios, location precedence, and the under-30-second Agent Runtime timing passed. End-to-end timings reported: 3 seconds for current weather, 5 seconds for a simple forecast, and 14 seconds for a forecast plus umbrella/jacket advice. Current Databricks run output or transcript has not been attached.
- [ ] T033 After T026, T029, and T030 are complete, redeploy the Agent Bricks agent with interaction logging integrated; deploy the dashboard App using `dashboard/app.yaml`, attach its Lakebase resource, identify its Postgres role, grant that role schema `USAGE` and the required table-column `SELECT`, and restrict access to authorized Databricks workspace users. Apply the updated `dashboard/sql/init.sql` to install the restricted cleanup function, then deploy the daily cleanup job from `dashboard/databricks.yml`. Verify both app deployments, the scheduled cleanup job, Lakebase retention/read permissions, dashboard refresh behavior, and that persisted records contain no credentials, tokens, unrelated conversation history, or unrelated personal details. Record any limitation in `README.md`.
  - User-reported final verification (2026-12-13): Agent and dashboard deployments, required identities and grants, scheduled cleanup, refresh behavior, retention, and persisted-record privacy checks passed. Current app/job run evidence and dashboard verification output have not been attached; keep this task open until captured.

**US5 Checkpoint**: After T033, run the US5 Independent Test, report
dashboard behavior and retention results, and pause for user review before
closing the feature.

## Dependencies and Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; the three app areas can be initialized in parallel.
- **Foundational (Phase 2)**: Depends on Setup. The geocoding/error contract must be in place before weather-tool work.
- **US1-US3 (Phases 3-5)**: Depend on the foundation. Implement in order because the MCP server and broker are shared; US3 also relies on forecast logic from US2.
- **US4 (Phase 6)**: Depends on US1-US3 so deployment and demonstrations cover all required capabilities.
- **US5 (Phase 7)**: T024 verifies Lakebase access and applies the schema from T023 before T025 implements the writer. The independent test depends on T026 interaction logging being deployed and the dashboard deployment in T033.
- **Polish (Phase 8)**: Depends on US1-US4 and the US5 implementation tasks T023-T031. T032 runs cross-capability location and latency checks; T033 redeploys the updated agent and dashboard. Run the US5 Independent Test and checkpoint after T033.

### User Story Dependencies

- **US1 (P1)**: Starts after the foundation; no dependency on another user story.
- **US2 (P1)**: Starts after the foundation; shares broker/server files with US1 and is implemented after it.
- **US3 (P1)**: Depends on US2 forecast logic.
- **US4 (P2)**: Depends on US1, US2, and US3.
- **US5 (P2)**: Depends on US4 for the deployed-agent interaction flow. T024 verifies the supported Lakebase path and applies the DDL before writer implementation. The three-record independent test runs after T033 deploys both the updated agent and dashboard.

### Parallel Opportunities

- T001-T003 can run in parallel because they initialize different app areas.
- T004 and T006 can run in parallel after Setup because they change separate packages.
- T019-T020 can run in parallel because the prompt and submission documentation are separate files.
- T025, T027, and T028 can be implemented in parallel after T024 because the agent writer, dashboard reader, and cleanup job are separate modules; T026 then integrates the writer into the agent.
- T029 and T030 can be implemented in parallel once their agreed endpoint contract is followed.

## Parallel Example: Setup

```text
Task: T001 Configure the MCP App files in mcp_server/
Task: T002 Scaffold the Agent Bricks project in agent/
Task: T003 Configure the dashboard App files in dashboard/
```

## Parallel Example: User Story 5

```text
Task: T025 Implement the agent-side Lakebase writer in agent/agent/interaction_store.py
Task: T027 Implement the dashboard-side Lakebase reader in dashboard/lakebase.py
Task: T028 Implement the daily Lakebase retention cleanup in dashboard/cleanup.py
```

## Implementation Strategy

1. Complete Setup and Foundational phases.
2. Deliver US1 as the smallest end-to-end increment, then add US2 and US3; each weather capability must have its required success and failure smoke checks.
3. Complete US4 to demonstrate all required tools through the deployed agent. This is the core submission MVP.
4. Complete US5 as a required dashboard deliverable, using one interaction table; retain all records from the previous 30 days plus the 50 newest, and purge older excess records daily. Forecast and recommendation details remain transient and are represented in the interaction's final answer and capability list.
5. Complete cross-cutting validation and record reproducible commands and outcomes in the README and quickstart.

## Phase 9: Convergence

- [X] T034 [US4] Redeploy the Agent Bricks agent containing the UI overlay; verify authorized browser access to `/`, its static assets, and an MCP-backed weather turn, then document the browser entry point and deployment verification in `README.md` and `specs/001-weather-mcp-agent/quickstart.md` per US4/AC2 (partial).
  - Reported progress (2026-12-08): The deployed UI session returned runtime configuration with `deployed: true`; a current-weather call to `get_current_weather` and its final answer are recorded in `docs/demonstrations.md`.
