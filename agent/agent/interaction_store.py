"""Privacy-limited persistence for completed weather interactions."""

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Literal

WEATHER_TOOLS = {
    "get_current_weather",
    "get_forecast",
    "get_travel_recommendation",
}

_EMAIL = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_PHONE = re.compile(r"(?<!\w)\+?\d[\d(). -]{7,}\d(?!\w)")
_BEARER = re.compile(r"\bBearer\s+\S+", re.IGNORECASE)
_DATABRICKS_TOKEN = re.compile(r"\bdapi[a-zA-Z0-9]{32,}\b")


@dataclass(frozen=True)
class WeatherInteraction:
    question: str
    location_name: str | None
    capabilities: list[str]
    outcome: Literal["success", "failure"]
    answer: str | None


def _text_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            block["text"]
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
            and isinstance(block.get("text"), str)
        )
    return ""


def _tool_result(message: Any) -> dict[str, Any] | None:
    artifact = getattr(message, "artifact", None)
    if isinstance(artifact, dict) and "ok" in artifact:
        return artifact

    content = _text_content(getattr(message, "content", None))
    try:
        result = json.loads(content)
    except (TypeError, ValueError):
        return None
    return result if isinstance(result, dict) and "ok" in result else None


def _resolved_location(result: dict[str, Any] | None) -> str | None:
    location = result.get("location") if result else None
    if not isinstance(location, dict):
        return None
    parts = [
        location.get("name"),
        location.get("admin1"),
        location.get("country"),
    ]
    display = ", ".join(
        str(part).strip()[:100] for part in parts if isinstance(part, str) and part.strip()
    )
    return display[:300] or None


def _safe_answer(value: str) -> str:
    value = _EMAIL.sub("[redacted]", value)
    value = _PHONE.sub(
        lambda match: (
            "[redacted]" if sum(char.isdigit() for char in match.group()) >= 10 else match.group()
        ),
        value,
    )
    value = _BEARER.sub("[redacted]", value)
    value = _DATABRICKS_TOKEN.sub("[redacted]", value)
    return value[:4000].strip()


def interaction_from_messages(messages: list[Any]) -> WeatherInteraction | None:
    """Build a compact record from tool calls and assistant messages, not the raw user prompt."""
    calls: list[tuple[str, dict[str, Any]]] = []
    call_names: dict[str, str] = {}
    tool_results: list[tuple[str, dict[str, Any] | None]] = []
    assistant_answers: list[str] = []

    for message in messages:
        for call in getattr(message, "tool_calls", []) or []:
            if not isinstance(call, dict):
                continue
            name = call.get("name")
            args = call.get("args")
            if not isinstance(name, str) or name not in WEATHER_TOOLS:
                continue
            calls.append((name, args if isinstance(args, dict) else {}))
            call_id = call.get("id")
            if isinstance(call_id, str):
                call_names[call_id] = name

        name = getattr(message, "name", None)
        call_id = getattr(message, "tool_call_id", None)
        if (not isinstance(name, str) or name not in WEATHER_TOOLS) and isinstance(
            call_id, str
        ):
            name = call_names.get(call_id)
        if isinstance(name, str) and name in WEATHER_TOOLS:
            tool_results.append((name, _tool_result(message)))
            continue

        if getattr(message, "type", None) in {"ai", "assistant"}:
            if not getattr(message, "tool_calls", None):
                if answer := _text_content(getattr(message, "content", None)).strip():
                    assistant_answers.append(answer)

    if not calls:
        return None

    capabilities = list(dict.fromkeys(name for name, _ in calls))
    labels = {
        "get_current_weather": "Current weather request",
        "get_forecast": "Forecast request",
        "get_travel_recommendation": "Travel recommendation request",
    }
    question_parts = []
    for name, args in calls:
        part = labels[name]
        if name == "get_forecast":
            days = args.get("days")
            if isinstance(days, int) and not isinstance(days, bool):
                part = f"{days}-day forecast request"
        elif name == "get_travel_recommendation":
            date = args.get("date")
            if isinstance(date, str) and len(date) <= 10:
                part = f"Travel recommendation request for {date}"
        if part not in question_parts:
            question_parts.append(part)

    latest_result = tool_results[-1][1] if tool_results else None
    outcome: Literal["success", "failure"] = (
        "success" if latest_result is not None and latest_result.get("ok") is True else "failure"
    )
    answer = _safe_answer(assistant_answers[-1]) if assistant_answers else None
    if outcome == "failure" and not answer:
        answer = "Weather request failed; no verified result is available."

    location_name = next(
        (
            display
            for _, result in reversed(tool_results)
            if (display := _resolved_location(result)) is not None
        ),
        None,
    )
    question = "; ".join(question_parts)
    if location_name:
        question = f"{question} in {location_name}"

    return WeatherInteraction(
        question=question[:500],
        location_name=location_name,
        capabilities=capabilities,
        outcome=outcome,
        answer=answer,
    )


def persist_weather_interaction(
    interaction: WeatherInteraction,
    *,
    workspace_client: Any | None = None,
) -> None:
    """Insert through a short-lived Lakebase OAuth credential; surface errors to the caller."""
    endpoint = os.environ["LAKEBASE_ENDPOINT"]
    if workspace_client is None:
        from databricks.sdk import WorkspaceClient

        workspace_client = WorkspaceClient()
    credential = workspace_client.postgres.generate_database_credential(endpoint=endpoint)

    import psycopg

    sslmode = os.getenv("PGSSLMODE", "require").lower()
    if sslmode not in {"require", "verify-ca", "verify-full"}:
        raise ValueError("Lakebase connections must use SSL")

    with psycopg.connect(
        host=os.environ["PGHOST"],
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=credential.token,
        sslmode=sslmode,
        connect_timeout=5,
        options="-c statement_timeout=5000",
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO public.weather_interactions
                    (question, location_name, capabilities, outcome, answer)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    interaction.question,
                    interaction.location_name,
                    interaction.capabilities,
                    interaction.outcome,
                    interaction.answer,
                ),
            )
