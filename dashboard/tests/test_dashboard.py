import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

DASHBOARD_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DASHBOARD_DIR))

import app as app_module
import cleanup as cleanup_module
import lakebase


def test_dashboard_page_has_loading_and_refresh_controls():
    response = app_module.app.test_client().get("/")

    assert response.status_code == 200
    assert b"Loading interactions" in response.data
    assert b'id="refresh"' in response.data
    assert b"setInterval" not in response.data


def test_interactions_endpoint_returns_newest_records(monkeypatch):
    records = [
        {
            "id": "record-1",
            "created_at": "2026-12-13T10:00:00Z",
            "question": "Current weather request in Porto, Portugal",
            "location_name": "Porto, Portugal",
            "capabilities": ["get_current_weather"],
            "outcome": "success",
            "answer": "Clear.",
        }
    ]
    monkeypatch.setattr(app_module, "get_recent_interactions", lambda: records)

    response = app_module.app.test_client().get("/api/interactions")

    assert response.status_code == 200
    assert response.json == {"ok": True, "interactions": records}


def test_interactions_endpoint_hides_storage_error_details(monkeypatch):
    def fail():
        raise RuntimeError("password=do-not-return")

    monkeypatch.setattr(app_module, "get_recent_interactions", fail)

    response = app_module.app.test_client().get("/api/interactions")

    assert response.status_code == 503
    assert response.json == {
        "ok": False,
        "error": "Interaction records are temporarily unavailable.",
    }
    assert b"do-not-return" not in response.data


def test_dashboard_query_limits_and_serializes_newest_rows(monkeypatch):
    row = (
        "record-1",
        datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc),
        "Current weather request in Porto, Portugal",
        "Porto, Portugal",
        ["get_current_weather"],
        "success",
        "Clear.",
    )
    cursor = Mock()
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    cursor.fetchall.return_value = [row]
    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    connection.cursor.return_value = cursor
    monkeypatch.setattr(lakebase, "connect_lakebase", lambda: connection)

    result = lakebase.get_recent_interactions()

    assert "ORDER BY created_at DESC, id DESC" in cursor.execute.call_args.args[0]
    assert "LIMIT 50" in cursor.execute.call_args.args[0]
    assert result[0]["created_at"] == "2026-12-13T10:00:00Z"
    assert result[0]["capabilities"] == ["get_current_weather"]


def test_cleanup_deletes_expired_rows_but_preserves_newest_50(monkeypatch):
    cursor = Mock()
    cursor.__enter__ = Mock(return_value=cursor)
    cursor.__exit__ = Mock(return_value=False)
    cursor.fetchone.return_value = (3,)
    connection = Mock()
    connection.__enter__ = Mock(return_value=connection)
    connection.__exit__ = Mock(return_value=False)
    connection.cursor.return_value = cursor
    monkeypatch.setattr(cleanup_module, "connect_lakebase", lambda: connection)

    deleted = cleanup_module.cleanup_expired_interactions()

    query = cursor.execute.call_args.args[0]
    assert "SELECT public.cleanup_weather_interactions()" in query
    assert deleted == 3


def test_cleanup_cli_sets_only_non_secret_database_settings(monkeypatch):
    for key in ("LAKEBASE_ENDPOINT", "PGHOST", "PGDATABASE", "PGUSER", "PGSSLMODE"):
        monkeypatch.setenv(key, "initial-value")
    called = []
    monkeypatch.setattr(
        cleanup_module,
        "cleanup_expired_interactions",
        lambda: called.append(True) or 0,
    )

    cleanup_module.main(
        [
            "--lakebase-endpoint",
            "projects/demo/branches/main/endpoints/primary",
            "--pg-host",
            "lakebase.example",
            "--pg-database",
            "weather",
            "--pg-user",
            "cleanup-role",
        ]
    )

    assert called == [True]
    assert os.environ["LAKEBASE_ENDPOINT"].endswith("/primary")
    assert os.environ["PGUSER"] == "cleanup-role"
