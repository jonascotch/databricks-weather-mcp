"""Daily retention cleanup for expired weather interactions."""

import argparse
import logging
import os
from collections.abc import Sequence

from lakebase import connect_lakebase

_logger = logging.getLogger(__name__)


def cleanup_expired_interactions() -> int:
    """Delete expired rows except for the 50 newest records."""
    with connect_lakebase() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT public.cleanup_weather_interactions()")
            return cursor.fetchone()[0]


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lakebase-endpoint", required=True)
    parser.add_argument("--pg-host", required=True)
    parser.add_argument("--pg-database", required=True)
    parser.add_argument("--pg-user", required=True)
    args = parser.parse_args(argv)
    os.environ["LAKEBASE_ENDPOINT"] = args.lakebase_endpoint
    os.environ["PGHOST"] = args.pg_host
    os.environ["PGDATABASE"] = args.pg_database
    os.environ["PGUSER"] = args.pg_user
    os.environ.setdefault("PGSSLMODE", "require")

    deleted = cleanup_expired_interactions()
    _logger.info("Removed %d expired weather interaction records.", deleted)


if __name__ == "__main__":
    main()
