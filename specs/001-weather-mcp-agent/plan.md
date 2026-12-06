# Implementation Plan: Databricks Weather MCP Agent

**Branch**: `001-weather-mcp-agent` | **Date**: 2026-12-06 | **Spec**:
[spec.md](spec.md)

**Input**: Feature specification from
`specs/001-weather-mcp-agent/spec.md`

## Summary

Build a Python FastMCP weather service backed by Open-Meteo and its free
geocoding service, then connect it to a LangGraph agent scaffolded and deployed
with the Agent Bricks CLI. Users ask weather questions with place names; the
agent extracts intent and place, while the service resolves the place to
coordinates, fetches normalized weather data, and returns documented outcomes.
Deploy the MCP service and a Python/Jinja interaction dashboard as separate
Databricks Apps, and connect the deployed Agent Bricks agent to the MCP App's
`/mcp` URL as an external MCP tool. Persist concise agent interaction records in
Lakebase so the dashboard can display recent weather questions, tool activity,
and outcomes.

## Technical Context

**Language/Version**: Python 3.12

**Primary Dependencies**: FastMCP with Streamable HTTP, HTTPX for Open-Meteo
requests, Databricks Agent Bricks CLI with its LangGraph template, Databricks
AgentKit workspace client/MCP integration, Lakebase Postgres driver

**Storage**: Lakebase Postgres stores dashboard interaction records shared by
the agent and dashboard. Weather API responses and location candidates remain
transient. Show the newest 50 records; provide a manual refresh button. Retain
all records from the previous 30 days plus the 50 newest, and run daily cleanup
to remove expired records outside that 50-record floor. The deployed Agent
Runtime is a Databricks App with its own service principal. Add the Lakebase
database as an app resource to provide its Postgres role and connection
environment variables; `agentbricks deploy` does not automatically configure
Lakebase. The agent writer uses the authenticated AgentKit workspace client to
generate short-lived database credentials. Configure the non-secret
`LAKEBASE_ENDPOINT` environment value with the Lakebase endpoint identifier;
the database resource supplies the `PG*` connection settings, not this endpoint
identifier.

**Testing**: Automated test suite is not required. Run Python syntax validation,
FastMCP tool discovery, and documented manual or scripted smoke checks for a
successful and relevant failure case for each MCP capability. Verify at least
one live Open-Meteo request where the provider is available.

**Target Platform**: Databricks Apps for the MCP server and dashboard; Agent
Bricks Runtime for the agent, deployed using the Agent Bricks CLI. Agent Runtime
deployments are Databricks Apps and run as their app service principal. Local
development and smoke validation are supported but do not replace deployment.
Deploy the first current-weather increment to Databricks after US1, then
redeploy and smoke-check the forecast and recommendation increments after US2
and US3.

**Project Type**: Python MCP web service plus a Databricks-hosted agent

**Performance Goals**: A user receives a successful weather answer or a clear
failure outcome within 30 seconds in the documented smoke scenario.

**Constraints**: Open-Meteo free access is for non-commercial use, has a
10,000-request daily limit, and has no uptime guarantee. No weather API key is
required. Support 1–7 forecast days, Celsius and Fahrenheit output, and the
specification's umbrella (>40% precipitation probability) and jacket
(daily low below 15°C / 59°F and daily high at or below 23°C) rules. Databricks
app calls require OAuth and app-use permission. The agent app must be
configured with a Lakebase resource and the required least-privilege
Postgres grants before persistence is implemented. Do not expose credentials or
guess unresolved locations.

**Scale/Scope**: Single learner/course demonstration and modest interactive
usage. No production availability target; the dashboard is a required,
read-only review surface.

## Constitution Check

### Pre-Research Gate

- **MCP-first tools**: Pass. The feature exposes current weather, forecast, and
  derived recommendation capabilities with documented inputs, units, and errors.
- **Broker/adapter boundary**: Pass. Provider requests, geocoding, parsing, and
  normalization belong in the adapter; MCP tools remain thin.
- **Useful recommendations**: Pass. The defined thresholds and supporting
  forecast values are returned with the judgment.
- **Typed, readable contracts**: Pass. Use Python annotations and consistent
  dict-shaped outputs; avoid unnecessary persistence and abstractions.
- **Proportionate verification**: Pass. The project requires smoke validation,
  tool discovery, and a real provider request when available, not a mandatory
  automated suite.
- **Secrets and deployment**: Pass. Open-Meteo needs no key; Databricks OAuth
  controls access to the app-hosted MCP service.
- **Dashboard scope**: Pass. The required dashboard is a separate Databricks
  App, uses the Python/Jinja pattern, and reads only limited weather interaction
  records from Lakebase.

No constitution violations require an exception.

### Post-Design Gate

- Tool operations and provider logic remain separated.
- Provider failures and unresolved locations have explicit error outcomes.
- No Open-Meteo credential is introduced. Lakebase stores only explicitly
  limited weather interaction records; dashboard persistence failure does not
  block weather responses.
- Lakebase access uses the Agent Runtime app's service principal through a
  configured Databricks Apps database resource and short-lived OAuth database
  credentials. The connection must be verified before implementing the writer.
- Databricks deployment and the directly connected external MCP tool path match
  the target platform. See the integration note in [research.md](research.md).

**Result**: Pass; no constitution exception required.

## Project Structure

### Documentation (this feature)

```text
specs/001-weather-mcp-agent/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── weather-mcp.md
└── tasks.md
```

### Source Code (repository root)

```text
agent/                         # Agent Bricks CLI LangGraph project
├── agent/                     # Agent logic and MCP connection
│   ├── agent.py
│   ├── mcps.py
│   └── interaction_store.py   # Best-effort interaction writes to Lakebase
├── agent.toml
└── pyproject.toml

mcp_server/
├── weather_mcp_server.py      # FastMCP tools and Streamable HTTP entry point
├── weather_broker.py          # Geocoding, HTTP, parsing, normalization, rules
├── requirements.txt
└── app.yaml                   # Databricks App start command

dashboard/
├── app.py                     # Read-only interaction API and dashboard routes
├── templates/
│   └── index.html             # Python/Jinja review dashboard
├── lakebase.py                # Lakebase access and interaction retention
├── cleanup.py                 # Daily retention-cleanup job entry point
├── sql/
│   └── init.sql               # Interaction table schema
├── requirements.txt
└── app.yaml                   # Separate Databricks App start command

README.md                      # Setup, architecture, tool list, attribution
docs/
├── agent-system-prompt.md
└── demonstrations.md          # Three questions, tool calls, final answers
```

The Agent Bricks CLI-generated files may add scaffold-specific modules; preserve
the clear separation between the agent project, `mcp_server/`, and
`dashboard/`. Configure Lakebase as a resource on the deployed Agent Runtime
app; the CLI provisions its managed agent stores but does not automatically
attach Lakebase. The agent writes interaction records using its app identity
after each weather interaction; the dashboard is read-only and refreshes only
when the learner selects its refresh button. A daily Databricks Workflow runs
`dashboard/cleanup.py`, retaining the 50 newest records even when older than
30 days and all records from the previous 30 days.

**Structure Decision**: Use one repository with an Agent Bricks CLI project at
`agent/`, a separately deployable MCP App under `mcp_server/`, and a separate
Python/Jinja dashboard App under `dashboard/`. Lakebase provides the durable
shared interaction history without coupling the dashboard to agent memory or
in-process state. Deploy and verify the MCP App and agent incrementally at the
end of each core weather user story so each capability is exercised on the
Databricks platform before the next story begins.

## Complexity Tracking

No constitution violations or additional architectural layers are proposed.
