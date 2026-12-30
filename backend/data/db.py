"""Small, reusable MySQL connection helper for the Flask application."""

import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]

# The old portable project kept its local environment file beside this module.
# Keep supporting it while allowing the documented project-root .env location.
load_dotenv(PROJECT_ROOT / ".env", override=False)
load_dotenv(Path(__file__).with_name(".env"), override=False)


class DatabaseConfigurationError(RuntimeError):
    """Raised when the local database username has not been configured."""


def get_connection():
    """Open a short-lived connection using environment-based configuration."""
    user = os.getenv("DB_USER", "").strip()
    if not user:
        raise DatabaseConfigurationError("DB_USER is missing from the local environment.")
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=user,
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "college_enquiry"),
        connection_timeout=8,
        charset="utf8mb4",
        use_unicode=True,
    )
