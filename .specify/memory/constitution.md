<!--
Sync Impact Report:
- Version change: unversioned scaffold -> 1.0.0
- Modified principles: none (initial constitution)
- Added sections: Core Principles, Additional Constraints, Development Workflow,
  Governance
- Removed sections: none
- Follow-up TODOs: none
-->
# Databricks Weather MCP Constitution

## Core Principles

### I. MCP-First Tool Design

The server MUST use Python and FastMCP and MUST expose callable tools for current
conditions, multi-day forecasts, and a derived weather recommendation.
Tool functions MUST remain thin: validate inputs, call the broker/adapter, and
return only documented dict-shaped results.
Each public tool MUST include a clear purpose, parameter descriptions, units,
and an explicit error contract. Tool names and signatures MUST be stable and
descriptive; breaking changes require a constitution amendment and migration
guidance.

### II. Broker/Adapter Boundary

HTTP requests, provider authentication, geocoding, response parsing, unit
conversion, and Open-Meteo-specific behavior MUST reside in a dedicated broker or
adapter module. MCP tools MUST NOT contain provider-specific HTTP or parsing
logic. The adapter MUST use only free Open-Meteo capabilities and MUST NOT
require a credit card or paid API tier.
Adapter operations MUST translate provider and network failures into predictable,
machine-readable dict results that do not expose credentials or raw internal
responses.

### III. Useful Derived Recommendations

The recommendation tool MUST derive a judgment from the forecast rather than
passthrough raw data. The implementation MUST document the decision rule,
including thresholds and units; for example, precipitation above 40 percent MAY
trigger an umbrella recommendation.
Location and date inputs MUST be resolved and validated consistently. The
response MUST distinguish observed forecast facts from the derived judgment and
MUST disclose relevant uncertainty or unsupported requests.

### IV. Typed, Readable Contracts

Public broker methods and MCP tool inputs/outputs SHOULD use Python type
annotations and named data shapes or TypedDicts where they improve the dict
contract. Clean dict outputs MUST use consistent keys, units, and error shapes
across tools.
Implementation MUST favor small functions, explicit names, standard library
features, and focused modules. Generated code or copied course examples MUST be
reviewed and adapted for this project's names, behavior, and errors; unexplained
complexity is prohibited.

### V. Proportionate Verification

Automated tests are optional for this learning assignment unless a later feature
specification makes them a requirement. Nevertheless, every implemented tool
MUST receive reproducible manual or scripted smoke validation covering at least
a successful request and a relevant failure mode.
Code submitted for use MUST pass available syntax checks and FastMCP tool
discovery. External calls MAY be cached or mocked in local verification, but
verified behavior MUST include at least one real free-provider call or a clearly
documented reason that the provider is unavailable.

## Additional Constraints

- Python and FastMCP are the required implementation technologies for the MCP
  server.
- Open-Meteo is the required weather provider. API and account secrets MUST be
  stored in Databricks secrets and MUST NOT be committed to source, examples,
  logs, or error output.
- The server MUST be usable as an external tool by a Databricks Agent Bricks
  agent answering natural-language weather questions.
- Deployment configuration and setup instructions MUST enable the MCP server and
  Agent Bricks integration to run in Databricks. The stretch dashboard, if
  implemented, MUST use Python and Jinja and MUST be deployable as a Databricks
  App.
- Network access SHOULD be limited to required weather-provider endpoints and
  Databricks services. Collected interaction data MUST avoid unnecessary personal
  information and MUST be retained only for the dashboard's stated purpose.

## Development Workflow

- Feature work MUST follow the repository's Spec Kit flow: constitution,
  specification, implementation plan, tasks, implementation, and review.
- The MCP tool catalog, broker contracts, recommendation rules, and deployment
  assumptions MUST be documented alongside their implementation.
- Changes are reviewed for thin tools, adapter isolation, contract consistency,
  secret safety, and reproducible smoke verification.
- This learning project does not require a production approval gate or mandatory
  CI/CD pipeline. If CI or deployment automation is added, it MUST remain simple,
  reproducible, and scoped to the verified learning deliverables.
- Stretch capabilities, including severe-weather alerts, historical lookup,
  cross-city comparison, and dashboards, MUST NOT reduce reliability or delay
  completion of the three required capabilities.

## Governance

This constitution is the highest-level project practice for specification,
implementation, and review. Specifications and plans that conflict with it MUST
be revised or MUST document an approved constitution exception.
Amendments require: a written rationale, the affected principles or sections,
and any migration or compatibility impact. Versioning follows semantic versioning:
a backward-incompatible principle removal or redefinition is MAJOR, a new
principle or materially expanded section is MINOR, and wording or clarifying
changes are PATCH.
Compliance MUST be checked before implementation plans are approved and before
work is reported complete. Ambiguity MUST be resolved in the specification
rather than introduced silently during implementation.

**Version**: 1.0.0 | **Ratified**: 2026-12-06 | **Last Amended**: 2026-12-06
