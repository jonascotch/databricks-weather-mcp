import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

from agent.interaction_store import (
    WeatherInteraction,
    interaction_from_messages,
    persist_weather_interaction,
)


def _message(*, name=None, content="", tool_calls=None, tool_call_id=None, message_type=None):
    return SimpleNamespace(
        name=name,
        content=content,
        tool_calls=tool_calls or [],
        tool_call_id=tool_call_id,
        type=message_type,
    )


def test_interaction_record_uses_weather_call_and_resolved_location_only():
    messages = [
        _message(
            message_type="human",
            content="I'm Alex, email alex@example.com; what's the weather in Porto?",
        ),
        _message(
            message_type="ai",
            tool_calls=[
                {
                    "id": "call-1",
                    "name": "get_current_weather",
                    "args": {"location": "Porto"},
                }
            ],
        ),
        _message(
            name="get_current_weather",
            tool_call_id="call-1",
            content=json.dumps(
                {
                    "ok": True,
                    "location": {
                        "name": "Porto",
                        "admin1": "Porto District",
                        "country": "Portugal",
                    },
                    "temperature_c": 9.3,
                }
            ),
        ),
        _message(
            message_type="ai",
            content="Current weather in Porto: 9.3 C. Contact alex@example.com.",
        ),
    ]

    interaction = interaction_from_messages(messages)

    assert interaction is not None
    assert interaction.question == (
        "Current weather request in Porto, Porto District, Portugal"
    )
    assert interaction.location_name == "Porto, Porto District, Portugal"
    assert interaction.capabilities == ["get_current_weather"]
    assert interaction.outcome == "success"
    assert interaction.answer == "Current weather in Porto: 9.3 C. Contact [redacted]."


def test_interaction_record_preserves_dates_and_redacts_phone_numbers():
    messages = [
        _message(
            message_type="ai",
            tool_calls=[
                {
                    "id": "call-1",
                    "name": "get_travel_recommendation",
                    "args": {"location": "Berlin", "date": "2026-12-09"},
                }
            ],
        ),
        _message(
            name="get_travel_recommendation",
            tool_call_id="call-1",
            content=json.dumps(
                {
                    "ok": True,
                    "location": {"name": "Berlin", "country": "Germany"},
                }
            ),
        ),
        _message(
            message_type="ai",
            content="For 2026-12-09, bring a jacket. Call +1 (415) 555-2671.",
        ),
    ]

    interaction = interaction_from_messages(messages)

    assert interaction is not None
    assert interaction.question == (
        "Travel recommendation request for 2026-12-09 in Berlin, Germany"
    )
    assert interaction.answer == "For 2026-12-09, bring a jacket. Call [redacted]."


def test_interaction_record_does_not_store_unresolved_location_input():
    messages = [
        _message(
            message_type="ai",
            tool_calls=[
                {
                    "id": "call-1",
                    "name": "get_forecast",
                    "args": {"location": "private home address", "days": 3},
                }
            ],
        ),
        _message(
            name="get_forecast",
            tool_call_id="call-1",
            content=json.dumps({"ok": False, "error": {"code": "location_not_found"}}),
        ),
        _message(message_type="ai", content="I couldn't resolve that location."),
    ]

    interaction = interaction_from_messages(messages)

    assert interaction is not None
    assert interaction.question == "3-day forecast request"
    assert interaction.location_name is None
    assert interaction.outcome == "failure"
    assert interaction.answer == "I couldn't resolve that location."


def test_interaction_record_skips_non_weather_turns():
    messages = [
        _message(
            message_type="ai",
            tool_calls=[{"id": "call-1", "name": "send_message", "args": {}}],
        )
    ]

    assert interaction_from_messages(messages) is None


def test_latest_unreadable_weather_result_is_not_reported_as_success():
    messages = [
        _message(
            message_type="ai",
            tool_calls=[
                {"id": "call-1", "name": "get_current_weather", "args": {"location": "Porto"}}
            ],
        ),
        _message(
            name="get_current_weather",
            tool_call_id="call-1",
            content=json.dumps(
                {"ok": True, "location": {"name": "Porto", "country": "Portugal"}}
            ),
        ),
        _message(
            name="get_current_weather",
            tool_call_id="call-1",
            content="not a structured weather result",
        ),
    ]

    interaction = interaction_from_messages(messages)

    assert interaction is not None
    assert interaction.outcome == "failure"
    assert interaction.answer == "Weather request failed; no verified result is available."


def test_persist_weather_interaction_uses_ssl_and_short_lived_credential(monkeypatch):
    execute = Mock()
    cursor = Mock()
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    cursor.execute = execute
    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    connection.cursor.return_value = cursor
    connect = Mock(return_value=connection)
    monkeypatch.setitem(sys.modules, "psycopg", SimpleNamespace(connect=connect))
    for key, value in {
        "LAKEBASE_ENDPOINT": "projects/demo/branches/main/endpoints/primary",
        "PGHOST": "lakebase.example",
        "PGPORT": "5432",
        "PGDATABASE": "weather",
        "PGUSER": "agent-role",
        "PGSSLMODE": "require",
    }.items():
        monkeypatch.setenv(key, value)
    workspace = SimpleNamespace(
        postgres=SimpleNamespace(
            generate_database_credential=Mock(
                return_value=SimpleNamespace(token="short-lived-token")
            )
        )
    )

    persist_weather_interaction(
        WeatherInteraction(
            question="Current weather request in Porto, Portugal",
            location_name="Porto, Portugal",
            capabilities=["get_current_weather"],
            outcome="success",
            answer="It is clear.",
        ),
        workspace_client=workspace,
    )

    workspace.postgres.generate_database_credential.assert_called_once_with(
        endpoint="projects/demo/branches/main/endpoints/primary"
    )
    assert connect.call_args.kwargs["password"] == "short-lived-token"
    assert connect.call_args.kwargs["sslmode"] == "require"
    assert "INSERT INTO public.weather_interactions" in execute.call_args.args[0]
    assert execute.call_args.args[1] == (
        "Current weather request in Porto, Portugal",
        "Porto, Portugal",
        ["get_current_weather"],
        "success",
        "It is clear.",
    )
