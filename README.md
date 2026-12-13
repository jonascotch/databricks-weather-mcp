# Databricks Weather MCP Agent

A Python/FastMCP weather service backed by Open-Meteo, connected to a
Databricks Agent Bricks LangGraph agent. The MCP service resolves human-readable
places, returns current conditions or forecasts, and derives umbrella and
jacket recommendations from forecast evidence.

## Architecture

```text
User -> Agent Bricks LangGraph agent -> Databricks MCP App (/mcp)
                                      -> FastMCP tools -> weather_broker
                                                       -> Open-Meteo APIs
                 agent -> Lakebase -> dashboard App (manual refresh)
```

- `mcp_server/` contains the separately deployed FastMCP service and the
  Open-Meteo broker.
- `agent/` contains the LangGraph agent, its system prompt, and the MCP
  connection configuration.
- `dashboard/` contains the separate Python/Jinja review dashboard, its
  Lakebase reader, and the scheduled retention-cleanup job.
- `specs/001-weather-mcp-agent/` contains the feature contract, implementation
  plan, and detailed setup and validation guide.

The public MCP tools are `get_current_weather`, `get_forecast`, and
`get_travel_recommendation`. Forecasts support 1–7 local dates. Umbrella advice
uses a strict precipitation probability threshold above 40%; jacket advice
requires a low below 15°C / 59°F and a high at or below 23°C / 73.4°F.

The dashboard and interaction writer are implemented but require their
Lakebase resource and Databricks deployments to be configured and verified;
see the [Lakebase and dashboard quickstart](specs/001-weather-mcp-agent/quickstart.md#lakebase-and-dashboard).

## Requirements

- Python 3.12 and `uv`
- A Databricks workspace with Databricks Apps and Agent Bricks CLI/Agent Runtime
- OAuth access to the workspace and permission to deploy Apps and agents
- Network access to Open-Meteo

Open-Meteo requires no API key for this non-commercial course project. Its free
service has a 10,000-request daily limit and no uptime guarantee. Weather data
is provided under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Include attribution to [Open-Meteo](https://open-meteo.com/) when presenting or
redistributing weather data.

## Run locally

Start the MCP server:

```bash
python -m pip install -r mcp_server/requirements.txt
python mcp_server/weather_mcp_server.py
```

The server uses Streamable HTTP at `/mcp` and listens on
`DATABRICKS_APP_PORT` (default `8000`). Use an MCP client to discover all three
tools and make a successful request plus a relevant failure request for each.

Run the Agent Bricks agent from its project directory:

```bash
cd agent
uv sync
agentbricks dev
```

The agent needs Databricks authentication and `WEATHER_MCP_URL`, set to the
MCP App's HTTPS URL ending in `/mcp`. The default agent prompt is maintained in
`agent/agent/weather_prompt.py`; the copyable prompt is
[`docs/agent-system-prompt.md`](docs/agent-system-prompt.md).

## Deploy to Databricks

Databricks deploys the source available in the selected workspace/project; it
does not automatically fetch the latest GitHub code. Pull or otherwise sync the
intended revision before deploying.

1. Create or select a Databricks App for the contents of `mcp_server/`.
   Deploy it using `mcp_server/app.yaml`, which starts the service and installs
   `mcp_server/requirements.txt`.
2. Verify that the MCP App is running, copy its HTTPS URL, and confirm the
   `/mcp` endpoint lists all three weather tools.
3. Configure `WEATHER_MCP_URL` for the Agent Bricks app as
   `https://<mcp-app-host>/mcp`. The repository's `agent/app.yaml` shows the
   environment setting.
4. Grant the deployed agent's service principal **CAN USE** permission on the
   MCP App. Databricks Apps MCP calls use OAuth; the server does not accept a
   hard-coded API token.
5. From `agent/`, use the installed Agent Bricks CLI to deploy the agent, for
   example:

   ```bash
   agentbricks --profile <profile> deploy <agent-name> --source .
   ```

6. Verify tool discovery and run current-weather, multi-day forecast, and
   recommendation questions against the deployed agent. Confirm the actual
   tool call, resolved location, forecast date, and final answer for each.

For exact workspace-specific app creation and deployment steps, use the
Databricks Apps and Agent Bricks CLI instructions available in your workspace;
CLI flags can vary by installed version. An App-hosted MCP server is connected
directly through its `/mcp` URL and does not need Unity Gateway registration.

### Interaction dashboard

The separate dashboard app is configured in `dashboard/app.yaml`; its Flask
page reads the latest 50 records from Lakebase and refreshes only when selected.
The weather agent writes a minimized interaction record using a short-lived
Lakebase OAuth credential. The daily cleanup job definition is in
`dashboard/databricks.yml`; deploy it with the Databricks CLI after assigning a
least-privilege cleanup service principal.

### Agent browser UI

The deployed Agent Bricks chat UI is served at the app root:
[`https://agent-bricks-weather-mcp-7474651628436562.aws.databricksapps.com/`](https://agent-bricks-weather-mcp-7474651628436562.aws.databricksapps.com/).
Open it as an authorized workspace user. The browser UI supplies its session ID
when loading runtime configuration; a direct request to `/api/ui/config` must
include `?session_id=<UUID>`. A deployed current-weather interaction through
the agent is recorded in [`docs/demonstrations.md`](docs/demonstrations.md).

## Validation and status

See the
[weather MCP quickstart](specs/001-weather-mcp-agent/quickstart.md) for local
smoke scenarios, Databricks setup, and user-reported results. Deployed-agent
permissions and demonstrations must be verified in the target workspace; local
tool tests do not establish that deployment access is configured.
