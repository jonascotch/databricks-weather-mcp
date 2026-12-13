"""FastMCP entry point for the Open-Meteo weather tools."""

from __future__ import annotations

import os

from fastmcp import FastMCP

import weather_broker

mcp = FastMCP("databricks-weather")


@mcp.tool
async def get_current_weather(location: str) -> dict:
    """Get current temperature, conditions, humidity, and wind for a place.

    Args:
        location: A city or other human-readable place name; coordinates are not required.

    Returns:
        A JSON-compatible result containing the resolved place and current weather,
        or {"ok": false, "error": {"code": ..., "message": ...}}.
        Error codes include location_not_found, ambiguous_location,
        geocoding_unavailable, weather_unavailable, and
        invalid_provider_response. An ambiguous_location error also contains a
        candidates list, for example:
        {"ok": false, "error": {"code": "ambiguous_location",
        "message": "More than one place matches. Specify a region or country.",
        "retryable": false, "candidates": [{"name": "Portland",
        "admin1": "Oregon", "country": "United States"}]}}.
    """
    return await weather_broker.get_current_weather(location)


@mcp.tool
async def get_forecast(location: str, days: int) -> dict:
    """Get a 1-to-7-day local-date forecast for a human-readable place.

    Args:
        location: A city or other human-readable place name; coordinates are not required.
        days: Number of forecast days requested, from 1 through 7 inclusive.

    Returns:
        A JSON-compatible result containing one normalized entry per requested
        local date, or {"ok": false, "error": {"code": ..., "message": ...}}.
        Invalid day counts return invalid_input. Location and provider failures
        use the same codes as get_current_weather; ambiguous_location includes
        candidate locations in error.candidates. For example, days=8 returns
        {"ok": false, "error": {"code": "invalid_input", "message":
        "The forecast length must be an integer from 1 through 7 days.",
        "retryable": false}}.
    """
    return await weather_broker.get_forecast(location, days)


@mcp.tool
async def get_travel_recommendation(location: str, date: str) -> dict:
    """Apply explicit umbrella and jacket rules to a local-date forecast.

    An umbrella is recommended only when precipitation probability is greater
    than 40%. A jacket is recommended only when the low is below 15°C (59°F)
    and the high is at or below 23°C (73.4°F).

    Args:
        location: A city or other human-readable place name.
        date: Local forecast date in YYYY-MM-DD format.

    Returns:
        A JSON-compatible result with recommendations, the forecast values and
        thresholds used as evidence, or {"ok": false, "error": {"code": ...,
        "message": ...}}. Invalid dates return invalid_input. A valid date
        outside the available forecast range returns date_out_of_range with
        the available local-date range in error.message. Ambiguous locations
        include candidates in error.candidates; provider failures use the
        documented geocoding_unavailable, weather_unavailable, or
        invalid_provider_response codes. For example:
        {"ok": false, "error": {"code": "date_out_of_range", "message":
        "Choose a date from <first-date> through <last-date> for a recommendation.",
        "retryable": false}}.
    """
    return await weather_broker.get_travel_recommendation(location, date)


if __name__ == "__main__":
    port = int(os.environ.get("DATABRICKS_APP_PORT", os.environ.get("PORT", "8000")))
    mcp.run(transport="http", host="0.0.0.0", port=port)
