"""Read-only Lakebase access for the interaction dashboard."""

import os
from datetime import timezone
from typing import Any


def connect_lakebase() -> Any:
    """Open an SSL Postgres connection using a short-lived workspace OAuth credential."""
    from databricks.sdk import WorkspaceClient
    import psycopg

    endpoint = os.environ["LAKEBASE_ENDPOINT"]
    credential = WorkspaceClient().postgres.generate_database_credential(endpoint=endpoint)
    sslmode = os.getenv("PGSSLMODE", "require").lower()
    if sslmode not in {"require", "verify-ca", "verify-full"}:
        raise ValueError("Lakebase connections must use SSL")

    return psycopg.connect(
        host=os.environ["PGHOST"],
        port=int(os.getenv("PGPORT", "5432")),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=credential.token,
        sslmode=sslmode,
        connect_timeout=5,
        options="-c statement_timeout=5000",
    )


def get_recent_interactions() -> list[dict[str, Any]]:
    """Return no more than the 50 newest interaction summaries."""
    with connect_lakebase() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, created_at, question, location_name, capabilities, outcome, answer
                FROM public.weather_interactions
                ORDER BY created_at DESC, id DESC
                LIMIT 50
                """
            )
            rows = cursor.fetchall()

    interactions = []
    for row in rows:
        created_at = row[1]
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        else:
            created_at = created_at.astimezone(timezone.utc)
        interactions.append(
            {
                "id": str(row[0]),
                "created_at": created_at.isoformat().replace("+00:00", "Z"),
                "question": row[2],
                "location_name": row[3],
                "capabilities": list(row[4]),
                "outcome": row[5],
                "answer": row[6],
            }
        )
    return interactions
