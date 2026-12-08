"""Configure the deployed weather MCP App as a direct external MCP server."""

import os
from urllib.parse import urlsplit

from databricks.sdk import WorkspaceClient
from databricks_langchain import DatabricksMCPServer


def build_mcp_servers() -> list[DatabricksMCPServer]:
    """Return the weather MCP App using the configured runtime URL and OAuth client."""
    url = os.environ.get("WEATHER_MCP_URL", "").strip()
    if not url:
        raise RuntimeError(
            "WEATHER_MCP_URL is required and must point to the deployed MCP App's /mcp endpoint."
        )

    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"https", "http"}
        or not parsed.netloc
        or parsed.path.rstrip("/") != "/mcp"
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError(
            "WEATHER_MCP_URL must be an HTTP(S) URL ending in /mcp without a query or fragment."
        )

    return [
        DatabricksMCPServer(
            name="weather",
            url=url,
            workspace_client=WorkspaceClient(),
        )
    ]
