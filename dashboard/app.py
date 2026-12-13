"""Read-only web dashboard for recent weather interactions."""

import logging
import os

from flask import Flask, jsonify, render_template

from lakebase import get_recent_interactions

_logger = logging.getLogger(__name__)
app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/interactions")
def interactions():
    try:
        records = get_recent_interactions()
    except Exception as error:
        _logger.error(
            "Unable to load weather interactions from Lakebase (%s)",
            type(error).__name__,
        )
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Interaction records are temporarily unavailable.",
                }
            ),
            503,
        )
    return jsonify({"ok": True, "interactions": records})


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("DATABRICKS_APP_PORT", "8000")),
    )
