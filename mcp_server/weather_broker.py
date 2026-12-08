"""Open-Meteo adapter for location resolution and weather retrieval."""

from __future__ import annotations

from datetime import date as date_type
import math
import re
import unicodedata
from typing import Any

import httpx

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT = httpx.Timeout(connect=3.0, read=8.0, write=3.0, pool=3.0)
UMBRELLA_THRESHOLD_PERCENT = 40
JACKET_LOW_THRESHOLD_C = 15.0
JACKET_MAX_HIGH_C = 23.0
DOMINANT_CITY_MIN_POPULATION = 100_000
DOMINANT_CITY_POPULATION_RATIO = 10

_WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _error(code: str, message: str, retryable: bool = False) -> dict[str, Any]:
    return {
        "ok": False,
        "error": {"code": code, "message": message, "retryable": retryable},
    }


def _normalized_words(value: str) -> set[str]:
    normalized = unicodedata.normalize("NFKD", value).casefold()
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    words = set(re.findall(r"[a-z0-9]+", normalized))
    if "usa" in words:
        words.remove("usa")
        words.update(("united", "states"))
    return words


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _location_candidate(raw: Any) -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None

    name = raw.get("name")
    latitude = _number(raw.get("latitude"))
    longitude = _number(raw.get("longitude"))
    if (
        not isinstance(name, str)
        or not name.strip()
        or latitude is None
        or longitude is None
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        return None

    candidate: dict[str, Any] = {
        "name": name.strip(),
        "latitude": latitude,
        "longitude": longitude,
    }
    for field in ("admin1", "country", "country_code", "timezone"):
        value = raw.get(field)
        if isinstance(value, str) and value.strip():
            candidate[field] = value.strip()
    population = raw.get("population")
    if isinstance(population, int) and not isinstance(population, bool) and population >= 0:
        candidate["population"] = population
    feature_code = raw.get("feature_code")
    if isinstance(feature_code, str) and feature_code.strip():
        candidate["feature_code"] = feature_code.strip()
    return candidate


def _candidate_matches_query(candidate: dict[str, Any], query_words: set[str]) -> bool:
    searchable = " ".join(
        str(candidate.get(field, ""))
        for field in ("name", "admin1", "country", "country_code")
    )
    return query_words.issubset(_normalized_words(searchable))


def _dominant_candidate(candidates: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Select an unmistakable capital or population-dominant exact place match."""
    capitals = [candidate for candidate in candidates if candidate.get("feature_code") == "PPLC"]
    if len(capitals) == 1:
        return capitals[0]

    if len(candidates) < 2 or any(
        not isinstance(candidate.get("population"), int) for candidate in candidates
    ):
        return None

    ranked = sorted(candidates, key=lambda candidate: candidate["population"], reverse=True)
    largest, second_largest = ranked[0], ranked[1]
    if (
        largest["population"] >= DOMINANT_CITY_MIN_POPULATION
        and largest["population"]
        >= DOMINANT_CITY_POPULATION_RATIO * max(second_largest["population"], 1)
    ):
        return largest
    return None


async def _request_json(
    url: str, params: dict[str, str | int], unavailable_code: str
) -> dict[str, Any]:
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException:
        return _error(unavailable_code, "The weather service timed out.", retryable=True)
    except httpx.HTTPStatusError as exc:
        retryable = exc.response.status_code == 429 or exc.response.status_code >= 500
        return _error(
            unavailable_code,
            "The location service is unavailable."
            if unavailable_code == "geocoding_unavailable"
            else "The weather service is unavailable.",
            retryable=retryable,
        )
    except httpx.HTTPError:
        return _error(
            unavailable_code,
            "The location service is unavailable."
            if unavailable_code == "geocoding_unavailable"
            else "The weather service is unavailable.",
            retryable=True,
        )
    except ValueError:
        return _error(
            "invalid_provider_response",
            "The weather provider returned an unsupported response.",
        )

    if not isinstance(payload, dict):
        return _error(
            "invalid_provider_response",
            "The weather provider returned an unsupported response.",
        )
    return {"ok": True, "data": payload}


async def resolve_location(location: str) -> dict[str, Any]:
    """Resolve human-readable place text to one location or a clear error."""
    if not isinstance(location, str) or not location.strip():
        return _error("invalid_input", "Enter a city or other supported place name.")

    query = location.strip()
    response = await _request_json(
        GEOCODING_URL,
        {"name": query, "count": 10, "language": "en", "format": "json"},
        "geocoding_unavailable",
    )
    if not response["ok"]:
        return response

    results = response["data"].get("results", [])
    if results is None:
        results = []
    if not isinstance(results, list):
        return _error(
            "invalid_provider_response",
            "The location service returned an unsupported response.",
        )
    if not results:
        return _error(
            "location_not_found",
            f"No supported location matched {query!r}.",
        )

    candidates = [_location_candidate(item) for item in results]
    if any(candidate is None for candidate in candidates):
        return _error(
            "invalid_provider_response",
            "The location service returned a match without usable coordinates.",
        )
    valid_candidates = [candidate for candidate in candidates if candidate is not None]

    query_words = _normalized_words(query)
    matching = [
        candidate
        for candidate in valid_candidates
        if _candidate_matches_query(candidate, query_words)
    ]
    requested_name_words = _normalized_words(query.split(",", maxsplit=1)[0])
    exact_name_matches = [
        candidate
        for candidate in matching
        if _normalized_words(candidate["name"]) == requested_name_words
    ]
    dominant = _dominant_candidate(exact_name_matches) if exact_name_matches else None
    plausible = (
        [dominant]
        if dominant is not None
        else exact_name_matches or matching or valid_candidates
    )
    if len(plausible) > 1:
        return {
            "ok": False,
            "error": {
                "code": "ambiguous_location",
                "message": "More than one place matches. Specify a region or country.",
                "retryable": False,
                "candidates": plausible,
            },
        }

    return {"ok": True, "location": plausible[0]}


def _location_details(location: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": location["name"],
        "admin1": location.get("admin1"),
        "country": location.get("country"),
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "timezone": location.get("timezone"),
    }


def _condition(weather_code: Any) -> str | None:
    code = _number(weather_code)
    if code is None or not code.is_integer():
        return None
    return _WEATHER_CODES.get(int(code))


async def get_current_weather(location: str) -> dict[str, Any]:
    """Return normalized current conditions for a resolved place."""
    resolved = await resolve_location(location)
    if not resolved["ok"]:
        return resolved
    place = resolved["location"]

    response = await _request_json(
        FORECAST_URL,
        {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m",
            "wind_speed_unit": "kmh",
            "timezone": "auto",
        },
        "weather_unavailable",
    )
    if not response["ok"]:
        return response

    current = response["data"].get("current")
    if not isinstance(current, dict):
        return _error(
            "invalid_provider_response",
            "The weather provider returned incomplete current conditions.",
        )

    temperature_c = _number(current.get("temperature_2m"))
    humidity = _number(current.get("relative_humidity_2m"))
    wind_speed = _number(current.get("wind_speed_10m"))
    condition = _condition(current.get("weather_code"))
    observed_at = current.get("time")
    if (
        temperature_c is None
        or humidity is None
        or not 0 <= humidity <= 100
        or wind_speed is None
        or wind_speed < 0
        or condition is None
        or not isinstance(observed_at, str)
    ):
        return _error(
            "invalid_provider_response",
            "The weather provider returned incomplete current conditions.",
        )

    return {
        "ok": True,
        "location": _location_details(place),
        "observed_at": observed_at,
        "temperature_c": temperature_c,
        "temperature_f": round(temperature_c * 9 / 5 + 32, 1),
        "conditions": condition,
        "humidity_percent": humidity,
        "wind_speed_kmh": wind_speed,
    }


async def get_forecast(location: str, days: int) -> dict[str, Any]:
    """Return exactly the requested number of normalized local-date forecasts."""
    if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 7:
        return _error(
            "invalid_input",
            "The forecast length must be an integer from 1 through 7 days.",
        )

    resolved = await resolve_location(location)
    if not resolved["ok"]:
        return resolved
    place = resolved["location"]

    response = await _request_json(
        FORECAST_URL,
        {
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "daily": (
                "temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max,weather_code"
            ),
            "forecast_days": days,
            "timezone": place.get("timezone") or "auto",
        },
        "weather_unavailable",
    )
    if not response["ok"]:
        return response

    daily = response["data"].get("daily")
    expected_fields = (
        "time",
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_probability_max",
        "weather_code",
    )
    if not isinstance(daily, dict) or any(
        not isinstance(daily.get(field), list)
        or len(daily[field]) != days
        for field in expected_fields
    ):
        return _error(
            "invalid_provider_response",
            "The weather provider did not return every requested forecast day.",
        )

    forecast: list[dict[str, Any]] = []
    for index in range(days):
        date = daily["time"][index]
        high_c = _number(daily["temperature_2m_max"][index])
        low_c = _number(daily["temperature_2m_min"][index])
        precipitation = _number(daily["precipitation_probability_max"][index])
        condition = _condition(daily["weather_code"][index])
        if (
            not isinstance(date, str)
            or high_c is None
            or low_c is None
            or precipitation is None
            or not 0 <= precipitation <= 100
            or condition is None
        ):
            return _error(
                "invalid_provider_response",
                "The weather provider returned an incomplete forecast day.",
            )
        forecast.append(
            {
                "date": date,
                "high_c": high_c,
                "high_f": round(high_c * 9 / 5 + 32, 1),
                "low_c": low_c,
                "low_f": round(low_c * 9 / 5 + 32, 1),
                "precipitation_probability_percent": precipitation,
                "conditions": condition,
            }
        )

    return {
        "ok": True,
        "location": _location_details(place),
        "forecast": forecast,
    }


async def get_travel_recommendation(location: str, date: str) -> dict[str, Any]:
    """Derive umbrella and jacket advice from one available local-date forecast."""
    if not isinstance(date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        return _error(
            "invalid_input",
            "Enter a valid forecast date in YYYY-MM-DD format.",
        )
    try:
        date_type.fromisoformat(date)
    except ValueError:
        return _error(
            "invalid_input",
            "Enter a valid forecast date in YYYY-MM-DD format.",
        )

    forecast_result = await get_forecast(location, 7)
    if not forecast_result["ok"]:
        return forecast_result

    forecast = forecast_result["forecast"]
    day = next((entry for entry in forecast if entry["date"] == date), None)
    if day is None:
        available_dates = [entry["date"] for entry in forecast]
        return _error(
            "date_out_of_range",
            "Choose a date from "
            f"{available_dates[0]} through {available_dates[-1]} for a recommendation.",
        )

    precipitation = day["precipitation_probability_percent"]
    high_c = day["high_c"]
    low_c = day["low_c"]
    umbrella_recommended = precipitation > UMBRELLA_THRESHOLD_PERCENT
    jacket_recommended = low_c < JACKET_LOW_THRESHOLD_C and high_c <= JACKET_MAX_HIGH_C

    return {
        "ok": True,
        "location": forecast_result["location"],
        "date": date,
        "umbrella_recommended": umbrella_recommended,
        "jacket_recommended": jacket_recommended,
        "evidence": {
            "precipitation_probability_percent": precipitation,
            "umbrella_threshold_percent": UMBRELLA_THRESHOLD_PERCENT,
            "high_temperature_c": high_c,
            "high_temperature_f": day["high_f"],
            "low_temperature_c": low_c,
            "low_temperature_f": day["low_f"],
            "jacket_threshold_c": JACKET_LOW_THRESHOLD_C,
            "jacket_threshold_f": 59.0,
            "jacket_max_high_c": JACKET_MAX_HIGH_C,
            "jacket_max_high_f": 73.4,
        },
        "limitations": [],
    }
