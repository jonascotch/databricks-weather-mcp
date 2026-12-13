# Quickstart: Databricks Weather MCP Agent

This guide validates the current-weather, forecast, and recommendation paths
locally and in Databricks. Exact CLI syntax should be confirmed against the
installed Databricks and Agent Bricks CLI versions.

## Prerequisites

- A Unity Catalog-enabled Databricks workspace with Databricks Apps and
  Agent Bricks CLI/Agent Runtime available in the workspace region.
- OAuth access to the workspace, permission to create/deploy apps and agents,
  and `CAN MANAGE` on the Lakebase project to add it as an app resource.
- Python 3.12, `uv`, Databricks CLI, and Agent Bricks CLI for local development.
- Network access to Open-Meteo.

Open-Meteo's public free API is suitable for this non-commercial course exercise,
requires no API key, has a 10,000-request daily limit, and has no uptime
guarantee. Include Open-Meteo attribution in the submission README.

## Local Development

1. Install the MCP server dependencies:

   ```bash
   python -m pip install -r mcp_server/requirements.txt
   ```

2. Start the server:

   ```bash
   python mcp_server/weather_mcp_server.py
   ```

   Confirm the Streamable HTTP endpoint responds at the configured `/mcp` path.
3. Use an MCP client to list the tools and inspect their input schemas.
4. Call each tool with one known location. Confirm successful current weather,
   forecast, and recommendation outputs.
5. Call each tool with a relevant failure case, including a nonexistent or
   ambiguous place and an invalid day count/date where supported. Confirm errors
   are clear and no fabricated weather is returned.
6. Make at least one real Open-Meteo request when the provider is available.
   Record the request and expected output in `docs/demonstrations.md`.

**Local HTTP smoke verification (2026-12-13):** A local FastMCP 4.2.9
Streamable HTTP server exposed all three tools. Live Open-Meteo checks returned
current conditions for Porto, Porto District, Portugal; a three-day Wellington
forecast for 2026-12-14 through 2026-12-16; and a recommendation for
2026-12-14 (3% precipitation, no umbrella recommendation, jacket recommended
with a 13.6°C low and 18.5°C high). Relevant failures also behaved as expected:
`Porto, Portugal` returned `ambiguous_location`, an eight-day forecast returned
`invalid_input`, and the impossible recommendation date `2026-02-31` returned
`invalid_input`. The current-weather MCP request took 2.05 seconds; this
measures the local tool call only, not the agent/model end-to-end response.
These checks do not verify deployed Agent Runtime behavior or location
precedence across conversation turns.

**Final Databricks verification (user-reported, 2026-12-13):** The updated
agent and MCP deployment passed the forecast-length, umbrella, positive and
negative jacket-threshold, and place-precedence scenarios. The interaction
writer, dashboard access and refresh, cleanup schedule, grants, retention, and
persisted-record privacy checks also passed. Reported end-to-end response
times were 3 seconds for current weather, 5 seconds for a simple forecast, and
14 seconds for a forecast plus umbrella/jacket advice. These workspace results
were reported by the user and were not independently reproduced from this
local environment. The reviewer requested current Databricks run output for
T014, T018, T032, and T033; attach those run records or transcripts here before
marking those verification tasks complete.

The Agent Bricks prompt source is `agent/agent/weather_prompt.py`; the copyable
version is in `docs/agent-system-prompt.md`. A client connected directly to the
MCP App does not automatically inherit that prompt. Add it to the client's
system instructions and verify that the client has enabled all three tools.
Prompt instructions guide tool selection but do not enforce it.

**US3 local verification (2026-12-08):** The broker suite passed 14 tests,
including strict umbrella and jacket thresholds, malformed dates, dates outside
the available forecast, and propagation of location errors. MCP discovery
returned all three tools. The Agent Bricks MCP 1.x client also discovered all
three tools and called the recommendation over Streamable HTTP. A live
Open-Meteo recommendation for Wellington, New Zealand succeeded for the first
available forecast date (2026-12-09); an impossible date returned
`invalid_input` and a date outside the forecast range returned
`date_out_of_range`.

**Place resolution refinement (2026-12-08):** For exact-name duplicates, the
resolver selects a unique Open-Meteo primary-capital match or a candidate whose
population is at least 100,000 and ten times every other candidate's population
when all candidate populations are known. Otherwise, it asks for clarification.
The answer includes the selected region and country. The live
`Berlin, Germany` geocoding response identifies Berlin, State of Berlin as the
primary capital with population 3,426,354; the second Berlin match in
Schleswig-Holstein has no population metadata.
If an ambiguous result still reaches the agent, the system prompt also permits
selection of a clearly canonical major city from the user's country/region and
the candidate details, retries with the full candidate name, and identifies the
selection in the answer. It asks only when the candidates remain comparable.

## Databricks MCP App

1. Create a Databricks App for the contents of `mcp_server/`.
2. Confirm `app.yaml` starts the service on `0.0.0.0` and
   `DATABRICKS_APP_PORT` (default 8000), with Streamable HTTP at `/mcp`.
3. Deploy the app and copy its HTTPS URL.
4. Connect an MCP client to `<app-url>/mcp` using Databricks OAuth; confirm tool
   discovery and one read-only weather call.

**Current deployment evidence (user-reported, 2026-12-08):** The MCP App is
available at
[`https://mcp-databricks-weather-7474651628436562.aws.databricksapps.com`](https://mcp-databricks-weather-7474651628436562.aws.databricksapps.com).
The current-weather path was tested for Berlin and the forecast path for Porto
in Databricks AI Playground; the user reports that location clarification and
the resulting answers were correct. These results do not confirm a deployed
Agent Runtime agent, its service-principal `CAN USE` permission, or the
out-of-range forecast-length behavior.

**Follow-up smoke results (user-reported, 2026-12-08):**

- A question without a location prompted for a city or place before producing
  a forecast.
- A request for a seven-day Berlin forecast returned seven dated entries with
  temperatures, conditions, and precipitation probabilities.
- A separate request for a 10-day forecast was rejected with the supported
  range of 1 through 7 days.
- A request for current weather in fictional Narnia on Zorg returned no
  weather data.
- The current-weather answer for Porto took 13 seconds; the user reports that
  Porto had to be disambiguated.
- The reported 10-day rejection satisfies the range-check scenario in
  Databricks AI Playground. The deployed Agent Runtime behavior is still
  unverified; its system prompt instructs it to explain the 1–7 day range and
  ask for a valid length.

- After syncing the MCP source that exposes `get_travel_recommendation`, a
  direct AI Playground request for umbrella and jacket advice in Berlin called
  that tool for `2026-12-09`. It resolved Berlin to State of Berlin, Germany
  and returned a 100% precipitation probability with temperatures of 0.1°C
  low and 7.0°C high; both recommendations were true. The final answer
  described the rain as heavy even though the recommendation result did not
  include precipitation intensity. The system prompt now explicitly prohibits
  inferring weather type or intensity from probability. This is a user-reported
  direct MCP Playground result, not a deployed Agent Runtime verification.

## Agent Bricks Agent

1. Scaffold the Agent Bricks CLI LangGraph project:

   ```bash
   agentbricks init --framework langgraph agent
   ```

2. Configure `agent/agent/mcps.py` with the deployed App URL ending in `/mcp`
   through the `WEATHER_MCP_URL` runtime setting. For local development, set it
   in `agent/.env`; for the deployed Agent Runtime App, configure the same
   setting in its environment. Do not register this App-hosted MCP server
   through Unity Gateway.
3. The Agent Bricks agent loads its prompt from
   `agent/agent/weather_prompt.py`. For a separate direct MCP client, copy the
   prompt from `docs/agent-system-prompt.md` into that client's system
   instructions. Then run the agent locally from the generated project:

   ```bash
   cd agent
   agentbricks dev
   ```
4. Ask at least three natural-language questions: one current-conditions
   question, one multi-day forecast question, and one recommendation question.
   Confirm each answer includes the relevant tool call and provider-derived
   facts.
5. Deploy the agent with `agentbricks deploy`. Grant the deployed agent's
   service principal `CAN USE` permission on the MCP App.
6. Repeat the three questions against the deployed agent. Save each question,
   tool call, and final answer in `docs/demonstrations.md`.

Before deploying, sync the intended source revision into the Databricks
workspace. A Databricks App deployment does not automatically pull the latest
code from GitHub. After deployment, refresh the MCP client/tool listing and
confirm `get_current_weather`, `get_forecast`, and `get_travel_recommendation`
are all available.

The MCP App is connected directly by URL as an external MCP tool. Databricks
documents that an App-hosted MCP server cannot itself be registered as a Unity
Gateway MCP Service; do not treat that unsupported registration step as a
deployment blocker.

### Agent browser UI verification

Open the deployed Agent Bricks chat UI at
[`https://agent-bricks-weather-mcp-7474651628436562.aws.databricksapps.com/`](https://agent-bricks-weather-mcp-7474651628436562.aws.databricksapps.com/)
while signed in as an authorized workspace user. The browser UI creates and
passes a session ID when it requests `/api/ui/config`; a direct request without
`session_id` returns `session_id is required`. For a direct check, add
`?session_id=<UUID>`.

**User-reported verification (2026-12-08):** The deployed UI session returned
runtime configuration with `deployed: true`, and a current-weather interaction
called `get_current_weather`. The actual tool result and final answer are in
[`docs/demonstrations.md`](../../docs/demonstrations.md). Do not include
session IDs or viewer identity in committed verification notes.

## Incremental Databricks Checkpoints

Deploy and smoke-check each core capability on the Databricks platform before
moving to the next user story:

1. After US1, deploy the MCP App, configure its URL and `CAN USE` permission
   for the agent, deploy the agent, and verify a current-weather question.
2. After US2, redeploy the MCP App and agent, then verify a multi-day forecast
   and an invalid day-count response.
3. After US3, redeploy the MCP App and agent, then verify an umbrella
   recommendation and both jacket cases: low below 15°C with high at or below
   23°C recommends a jacket; high above 23°C does not, even when the low is
   below 15°C. Confirm the forecast range and thresholds are provided.
4. Once all three checkpoints pass, repeat the three submission demonstrations
   against the final deployed agent and record them in
   `docs/demonstrations.md`.

## Lakebase and Dashboard

`dashboard/sql/init.sql` creates the one privacy-limited interaction table,
the UTC 30-day expiry trigger, and the newest-first index. Apply it as an
authorized database owner after confirming the target Lakebase project,
branch, and database. Do not store forecast or recommendation payloads.

The direct Postgres path has been verified for the deployed Agent Runtime:
the Lakebase database resource supplies `PGHOST`, `PGDATABASE`, `PGUSER`,
`PGPORT`, and `PGSSLMODE`; `LAKEBASE_ENDPOINT` is a separate, non-secret
endpoint identifier. The writer and dashboard obtain short-lived credentials
with `WorkspaceClient().postgres.generate_database_credential(endpoint=...)`.
Connections require SSL. Do not place OAuth credentials in app configuration,
job parameters, or source.

**Agent resource and grants:** `agent/app.yaml` declares the Lakebase resource
and endpoint. The app runs as its service principal. The verified agent role
has schema `USAGE` and table `INSERT`, without table read/update/delete or
sequence grants; `id` is generated by `gen_random_uuid()`. The database-level
`CREATE` grant was safely revoked while retaining `CONNECT` and `INSERT`.
Confirm these grants after future app resource changes.

**Dashboard app:** `dashboard/app.yaml` declares the same Lakebase resource and
endpoint for the separate dashboard app. Deploy the app, identify its generated
service principal/`PGUSER`, and grant that role schema `USAGE` plus `SELECT`
only on the columns returned by the reader (`id`, `created_at`, `question`,
`location_name`, `capabilities`, `outcome`, and `answer`). Revoke the
resource-provided database-level `CREATE` grant when safe. Restrict the
dashboard App's access to authorized workspace users in Databricks Apps.

**Daily cleanup workflow:** `dashboard/databricks.yml` defines a daily 03:00
UTC Lakeflow Job using the `dashboard/cleanup.py` Python script. It runs under
a dedicated cleanup service principal. Apply the latest
`dashboard/sql/init.sql` so the restricted cleanup function exists. Grant the
cleanup database role schema `USAGE` and `EXECUTE` on
`public.cleanup_weather_interactions()` only; the `SECURITY DEFINER` function
deletes expired rows outside the newest 50 without granting the job table-level
`DELETE` or `SELECT`. Set the bundle variables
`cleanup_service_principal` and `cleanup_database_user` to its application ID
and Lakebase role; update `lakebase_host`, `lakebase_database`, or
`lakebase_endpoint` with the values for the target resource. Validate and
deploy the bundle from `dashboard/` with the Databricks CLI.

After deployment, ask the agent a weather question and select **Refresh**.
Verify the dashboard shows the question summary, resolved location, tool
activity, outcome, answer, and timestamp. Check the newest-first 50-row limit,
loading/empty/storage-error states, and that cleanup retains all records less
than 30 days old plus the 50 newest. The writer logs a generic error without
credential details and does not suppress the weather answer if storage fails.

**Implementation and deployment status (user-reported, 2026-12-13):** The
Agent Runtime writer, dashboard reader/UI, and cleanup job are implemented and
deployed. The user reports that the dashboard resource, read grants, cleanup
service principal and grants, workflow schedule, refresh behavior, retention,
and privacy checks all passed. Current App/Job run outputs are not attached;
T033 remains open until those deployment and verification records are captured.

### Operational notes

**When the dashboard reports a storage error**

1. Check the Databricks dashboard App status and recent app logs. The endpoint
   intentionally returns a generic `503` message; use server logs for the
   exception type, not for credentials or connection strings.
2. Confirm the dashboard App has the Lakebase resource bound and its
   `LAKEBASE_ENDPOINT`, `PGHOST`, `PGDATABASE`, and `PGUSER` settings match
   that resource. Check that SSL is required and that the short-lived database
   credential can be generated by the App identity.
3. Verify that the dashboard database role has `CONNECT`, schema `USAGE`, and
   `SELECT` on the columns listed below. If weather answers work but records
   are missing, check the Agent App logs for the generic
   `Weather interaction persistence failed` entry and verify the writer role's
   grants. Logging is best-effort and does not block the weather answer.
4. Never print or paste the generated OAuth credential into logs or support
   notes.

**Expected Lakebase grants**

| Runtime identity | Required grants | Must not have |
|---|---|---|
| Agent App role | Database `CONNECT`; schema `public` `USAGE`; `INSERT` on `public.weather_interactions` | Database/schema `CREATE`; table `SELECT`, `UPDATE`, or `DELETE`; sequence grants |
| Dashboard App role | Database `CONNECT`; schema `public` `USAGE`; `SELECT` on `id`, `created_at`, `question`, `location_name`, `capabilities`, `outcome`, and `answer` | `CREATE`, `INSERT`, `UPDATE`, or `DELETE` |
| Cleanup job role | Database `CONNECT`; schema `public` `USAGE`; `EXECUTE` on `public.cleanup_weather_interactions()` | `CREATE`; table-level `SELECT` or `DELETE` |

The cleanup function is `SECURITY DEFINER`; do not grant the cleanup role
direct table access. Lakebase resource binding may supply database-level
`CREATE`; revoke it when safe and recheck after resource changes or redeploys.

**Confirm cleanup is running and retaining the right rows**

1. In Databricks Workflows/Lakeflow Jobs, check the cleanup job's latest run
   status, task output, and its daily 03:00 UTC schedule. A successful task
   logs the number of deleted rows.
2. In a non-production database, prepare known records with controlled
   creation/expiry times, run the job, and compare the rows before and after.
   All records younger than 30 days and the 50 newest records must remain;
   only expired records outside the newest 50 may be removed.
3. Do not seed or delete test records in production. Investigate an unexpected
   deletion count or failed run using the job logs and owner-authorized
   read-only queries before changing grants or rerunning cleanup.

## Expected Outcomes

- All three tools are discoverable and return the documented response shapes.
- Unique place names are resolved without requiring the user to enter
  coordinates; ambiguous or missing locations trigger clarification.
- Open-Meteo and location-resolution failures are reported without stack traces
  or fabricated data.
- Recommendations cite their forecast values and the 40% umbrella threshold;
  jacket advice requires a low below 15°C and a high at or below 23°C.
- The deployed Agent Bricks agent calls the deployed MCP App for all three
  demonstration questions.
- The separately deployed dashboard shows the latest 50 weather interactions
  after a user-triggered refresh. The daily cleanup retains all records from
  the previous 30 days and the 50 newest, and removes records older than
  30 days outside the newest 50.
- The README contains setup instructions, provider attribution, and links or
  references to the demonstration evidence.
