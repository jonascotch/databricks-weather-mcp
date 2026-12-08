# Research: Databricks Weather MCP Agent

**Date**: 2026-12-06

## Decisions

### Weather and place lookup

- **Decision**: Use Open-Meteo's free Geocoding API to resolve a place name to
  coordinates, then its Weather Forecast API for current and daily forecast
  data.
- **Rationale**: The geocoding endpoint accepts a location name or postal code
  and returns matching candidates with latitude, longitude, country, and
  administrative-area fields. The weather endpoint takes latitude and
  longitude and supports current conditions and daily forecast variables.
  Neither endpoint requires an API key for the specified non-commercial course
  exercise.
- **Alternatives considered**: National Weather Service (US-only) and
  WeatherAPI.com (requires free-account signup and key) were listed in the
  assignment. Open-Meteo best matches the selected provider and zero-key
  requirement.
- **Constraints**: Open-Meteo's public free tier is for non-commercial use, is
  limited to 10,000 requests per day, and has no uptime guarantee. Weather data
  requires CC BY 4.0 attribution; document Open-Meteo and data attribution in
  the README. Use only a small number of requested variables and handle provider
  failure explicitly.
- **Duplicate-name resolution**: The broker prefers a unique Open-Meteo
  primary-capital (`PPLC`) match or a population-dominant match when metadata is
  available. If an ambiguous result still reaches the agent, its system prompt
  allows selecting a clearly canonical major city using the user's stated
  country/region and candidate details (for example Berlin, Germany), then
  retrying with the full candidate name. The final answer identifies the
  selected region and country. If the candidates are comparable, ask the user.

### Databricks MCP hosting and connection

- **Decision**: Host the FastMCP server as a Databricks App using Streamable
  HTTP. Configure the Agent Bricks agent to connect directly to the App's
  `https://<app-hostname>/mcp` URL as an external MCP tool.
- **Rationale**: Databricks documents this as the supported path for an
  MCP server hosted on Databricks Apps. The app must listen on
  `0.0.0.0` and `DATABRICKS_APP_PORT` (default 8000); include app dependencies
  and a start command. Databricks Apps callers require OAuth and `CAN USE`
  permission.
- **Important integration distinction**: A Databricks Apps-hosted MCP server
  cannot be registered as a Unity Gateway MCP Service. Unity Gateway external
  MCP registration applies to self-hosted or third-party servers. For this
  project, direct App URL configuration still makes the server an external MCP
  tool to the agent, and avoids an unsupported registry step.
- **Authentication**: The deployed agent calls the MCP App as its app service
  principal. Grant that identity `CAN USE` on the MCP App. Local agent
  development calls with the OAuth identity in the Databricks CLI profile;
  personal access tokens are not supported for Databricks Apps MCP calls.
- **Alternatives considered**: Host MCP outside Databricks Apps and register it
  through Unity Gateway, or use an older legacy AgentServer App template.
  Hosting the required MCP service as an App makes Unity Gateway registration
  unsupported; current Databricks docs recommend the Agent Bricks CLI for new
  custom agents.

### Agent framework and deployment

- **Decision**: Use the Agent Bricks CLI's LangGraph template for the custom
  agent, connect the MCP App through `agent/mcps.py`, develop locally, and
  deploy with the CLI.
- **Rationale**: Databricks recommends Agent Bricks CLI for new custom agents;
  it scaffolds a project, runs locally, and deploys to Agent Runtime. Its
  Databricks Apps-hosted MCP integration explicitly uses a
  `DatabricksMCPServer` configured with the App's `/mcp` URL.
- **Alternatives considered**: OpenAI Agents SDK is another supported CLI
  template. The legacy `AgentServer` Apps flow is available but Databricks
  directs new agents to Agent Bricks CLI.
- **Operational note**: Agent Bricks CLI is documented as Beta as of the
  planning date. Workspace, model-serving region, and entitlement availability
  must be confirmed during setup.

### Interaction dashboard and persistence

- **Documentation checked**: 2026-12-06.

- **Decision**: Implement the requested dashboard as a separate read-only
  Python/Jinja Databricks App. The deployed agent writes one privacy-limited
  interaction record to Lakebase after each weather interaction; the dashboard
  reads the newest 50 records and refreshes only when the user selects its
  refresh button. Retain all records from the previous 30 days plus the 50
  newest records, and run daily cleanup to purge older rows outside that floor.
- **Rationale**: The user explicitly requested the dashboard as an implemented
  deliverable and selected Lakebase, a 50-record view, manual refresh, and
  retention that preserves at least 50 records while expiring older excess
  records after 30 days. Separate Apps cannot rely on shared process memory. Manual
  refresh avoids repeated database reads while keeping the demonstration easy
  to update on demand.
  Databricks documents Agent Runtime as running on Databricks Apps under the
  deployed app's service principal. Databricks Apps support adding Lakebase as
  an app resource, which creates a matching Postgres role and injects database
  connection variables. AgentKit exposes an authenticated workspace client;
  use it to obtain short-lived Lakebase credentials for the Postgres driver.
  This supports direct agent-to-Lakebase access, but the Lakebase resource and
  table-level permissions must be configured explicitly: `agentbricks deploy`
  only automatically grants its app identity access to managed memory, session,
  and run-state stores. Adding the resource grants database `CONNECT` and
  `CREATE`; grant only the needed schema/table privileges, and verify whether
  the database-level `CREATE` grant can be safely revoked without affecting the
  app resource. Document any platform-required broader grant. The Day 3
  dashboard's separate Flask/Jinja App is the UI pattern reference; the weather
  dashboard adds a shared durable store because it reads agent interactions.
- **Connection verification gate**: Before implementing the agent writer, add
  the Lakebase Autoscaling database as a resource to the deployed Agent Runtime
  app. Verify its app service-principal identity, injected `PGHOST`, `PGDATABASE`,
  `PGUSER`, `PGPORT`, and `PGSSLMODE` settings, configure the non-secret
  `LAKEBASE_ENDPOINT` identifier, and verify an SSL Postgres connection using a
  short-lived credential from the authenticated AgentKit workspace client.
  Grant the agent role only the required schema/table privileges, such as
  `USAGE` and `INSERT`; verify whether the resource's database-level `CREATE`
  grant can be revoked safely and document it if not. Do not assume that Agent
  Bricks CLI deployment attaches this resource or grants table-level
  permissions.
- **Course-project prior art**: The sibling `databricks-ticketing-system`
  configures the app's Lakebase endpoint through `ENDPOINT_NAME` and calls
  `WorkspaceClient().postgres.generate_database_credential()`. The sibling
  `databricks-vector-weather-retrieval-system` uses a non-secret
  `LAKEBASE_ENDPOINT` app setting and generates a fresh OAuth credential for
  each connection. These examples corroborate the connection pattern for
  Databricks Apps; Agent Runtime support is established by its documented app
  identity and resource model above, and must still be verified in the target
  workspace.
- **Lesson implementation reference**: Use
  `databricks-lakebase-app-day-3` as course-aligned implementation prior art for
  future work in this feature. Its separate `mcp_server/` app uses FastMCP
  `@mcp.tool` decorators, a broker module for provider integration, a
  requirements resource in `app.yaml`, and `mcp.run(transport="http",
  host="0.0.0.0", port=...)` for Streamable HTTP. Reuse those structural
  patterns where applicable; do not copy its Alpaca-specific behavior,
  credentials, or unrelated Lakebase logic.
- **Fallback if direct Postgres access is unavailable**: Before writing the
  persistence implementation, update the plan and contract to use the Lakebase
  Data API over HTTPS with the AgentKit workspace authorization headers and a
  corresponding Postgres role. Verify the API identity and minimum table
  privileges first. Do not substitute static credentials or proceed with an
  unverified path.
- **Interaction boundary**: Persist only the question, resolved place when
  available, weather tool activity, outcome, final answer or user-safe failure
  summary, and timestamps. Do not retain credentials, tokens, raw provider
  responses, or unrelated conversation history. A Lakebase write failure must
  be logged and must not prevent the agent from returning its answer.
- **Alternatives considered**: Unity Catalog Delta table, an in-memory store,
  or a dashboard without persistence. Lakebase was selected by the user and
  supports a shared transactional store; in-memory state cannot be shared
  across separately deployed Apps, while a dashboard without a persisted
  interaction record cannot meet the review requirement.

### Verification

- **Decision**: Do not require a full automated suite. Validate syntax and MCP
  tool discovery, then document repeatable success and failure smoke scenarios
  for all three required tools and one real provider request when available.
- **Rationale**: This meets the learning assignment and the project
  constitution's proportionate verification rule without introducing a test
  framework or CI requirement.
- **Alternatives considered**: Full unit/integration suites and CI are deferred
  because the user specified a learning exercise and the constitution makes
  automated tests optional.

## Sources

- [Open-Meteo Weather Forecast API](https://open-meteo.com/en/docs) — coordinates,
  current weather, forecast variables, and daily forecast options.
- [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api) —
  location-name/postal-code search and candidate metadata.
- [Open-Meteo pricing](https://open-meteo.com/en/pricing) — free-tier limits,
  non-commercial use, uptime, and attribution/license information.
- [Databricks: Host an MCP server on Databricks Apps](https://docs.databricks.com/aws/en/agents/mcp-tools/custom-mcp)
  — App deployment requirements, `/mcp` URL, Agent Bricks CLI integration, and
  App-hosted registry limitation.
- [Databricks: Agent Bricks CLI](https://docs.databricks.com/aws/en/agents/custom-agents/agent-bricks-cli)
  — CLI lifecycle, supported templates, local development, and deployment.
- [Databricks: Register external MCP servers](https://docs.databricks.com/aws/en/ai-gateway/register-mcp-service)
  — Unity Gateway registration, prerequisites, and limitations.
- [Databricks: Call MCP tools from a Python agent](https://docs.databricks.com/aws/en/agents/custom-agents/use-mcp-tools)
  — OAuth, tool discovery, local tests, and deployed app access.
- [Databricks: Configure an app with `app.yaml`](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/app-runtime)
  — start command, environment, port, and health-check behavior.
- [Databricks: Lakebase](https://docs.databricks.com/aws/en/oltp/projects/)
  — managed Postgres capabilities and application use cases.
- [Databricks: Build applications with Lakebase](https://docs.databricks.com/aws/en/oltp/projects/build-applications)
  — Databricks Apps identity and Lakebase connectivity guidance.
- [Databricks: Agent Runtime](https://docs.databricks.com/aws/en/agents/deploy/agent-runtime)
  — Agent Runtime runs on Databricks Apps and uses the deployed app's service
  principal; other resources require explicit permissions.
- [Databricks: Agent Server](https://docs.databricks.com/aws/en/agents/deploy/agent-server)
  — AgentKit's authenticated workspace client and authorization headers.
- [Databricks: Add a Lakebase resource to a Databricks App](https://docs.databricks.com/aws/en/dev-tools/databricks-apps/lakebase)
  — Lakebase app-resource setup, role creation, and injected connection settings.
- [Databricks: Lakebase authentication](https://docs.databricks.com/aws/en/oltp/projects/authentication)
  — OAuth database credentials and token rotation.
- [Databricks: Lakebase Data API](https://docs.databricks.com/aws/en/oltp/projects/data-api)
  — OAuth-authenticated HTTPS fallback for CRUD operations.
