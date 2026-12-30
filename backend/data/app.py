"""Flask app serving the existing static website and MySQL-backed APIs."""

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
import re
import sys
import json
import os
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from flask import Flask, jsonify, request, send_from_directory
from mysql.connector import Error as MySQLError

try:  # Works both as `python backend/data/app.py` and as an imported package.
    from . import chatbot
    from .db import DatabaseConfigurationError, get_connection
except ImportError:  # pragma: no cover - exercised by the Windows launcher
    import chatbot
    from db import DatabaseConfigurationError, get_connection


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
TRANSLATION_URL = os.getenv(
    "TRANSLATION_URL",
    "http://127.0.0.1:5503/translate"
)


def translate_text(text, source, target):
    payload = {
        "text": text,
        "source": source,
        "target": target
    }

    data = json.dumps(payload).encode("utf-8")

    req = Request(
        TRANSLATION_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urlopen(req, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result["translation"]

def _json_safe(value):
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _success(data, status=200):
    return jsonify({"ok": True, "data": _json_safe(data)}), status


def _error(message, status):
    return jsonify({"ok": False, "error": message}), status


def _read_rows(sql, params=()):
    connection = get_connection()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        connection.close()


def _database_error():
    error = sys.exc_info()[1]
    error_code = getattr(error, "errno", None)
    app.logger.error("Database request failed (connector code: %s)", error_code or "configuration")
    if error_code == 1045:
        message = "MySQL rejected the configured credentials. Check DB_USER and DB_PASSWORD in the project .env file."
    elif error_code == 1049:
        message = "The configured MySQL database does not exist. Check DB_NAME or create/import the database first."
    elif error_code == 1146:
        message = "A required database table is missing. Apply the base SQL setup and placement migration in MySQL Workbench."
    elif error_code == 1054:
        message = "A required database column is missing. Check that the database schema matches the supplied SQL files."
    elif isinstance(error, DatabaseConfigurationError):
        message = "DB_USER is missing. Set the local MySQL username in the project .env file."
    else:
        message = "The database request failed. Check that MySQL is running, the .env settings are correct, and required tables exist."
    return _error(message, 503)


@app.get("/")
def home():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/api/health")
def health():
    try:
        rows = _read_rows("SELECT 1 AS connected")
        return _success({"service": "ACNJ Flask backend", "database": bool(rows and rows[0]["connected"])})
    except (MySQLError, DatabaseConfigurationError):
        return _database_error()


@app.get("/api/courses")
def courses():
    try:
        return _success(chatbot.get_courses())
    except (MySQLError, DatabaseConfigurationError):
        return _database_error()


@app.get("/api/departments")
def departments():
    try:
        return _success(chatbot.get_departments())
    except (MySQLError, DatabaseConfigurationError):
        return _database_error()


@app.get("/api/facilities")
def facilities():
    try:
        return _success(chatbot.get_facilities())
    except (MySQLError, DatabaseConfigurationError):
        return _database_error()


@app.get("/api/admissions")
def admissions():
    name = request.args.get("course", "").strip()
    if len(name) > 150:
        return _error("The course name is too long.", 400)
    try:
        return _success(chatbot.get_admissions(name or None))
    except (MySQLError, DatabaseConfigurationError):
        return _database_error()


@app.get("/api/placements")
def placements():
    course = request.args.get("course", "").strip()
    year = request.args.get("year", "").strip()
    status = request.args.get("status", "").strip().upper()
    unsupported_filters = ("company", "role", "location")
    if (any(request.args.get(key, "").strip() for key in unsupported_filters)
            or len(course) > 150
            or (year and not re.fullmatch(r"20\d{2}-(?:20)?\d{2}", year))
            or status not in ("", "DEMO", "VERIFIED")):
        return _error("This database stores course summaries. Use course, year, or status=DEMO|VERIFIED filters.", 400)
    try:
        return _success(chatbot.get_placement_summaries(course or None, year or None, status or None))
    except (MySQLError, DatabaseConfigurationError):
        return _database_error()


@app.post("/api/chat")
def chat():
    if not request.is_json:
        return _error("Send a JSON request with a question field.", 415)

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return _error("The JSON request body must be an object.", 400)

    question = payload.get("question")
    session_id = payload.get("session_id", "web-session")

    if not isinstance(question, str) or not question.strip():
        return _error("Please enter a question.", 400)

    if len(question) > 2000:
        return _error("The question is too long. Please keep it under 2,000 characters.", 400)

    if not isinstance(session_id, str):
        return _error("The session_id must be text.", 400)

    language = payload.get("language", "eng_Latn")

    supported_languages = {
        "eng_Latn", "hin_Deva", "mar_Deva", "ben_Beng",
        "tam_Taml", "tel_Telu", "guj_Gujr", "pan_Guru",
        "kan_Knda", "mal_Mlym", "ory_Orya", "urd_Arab"
    }

    if language not in supported_languages:
        return _error("Unsupported language selected.", 400)

    try:
        original_question = question.strip()

        if language == "eng_Latn":
            english_question = original_question
        else:
            english_question = translate_text(
                original_question, language, "eng_Latn"
            )

        answer = chatbot.answer_question(
            english_question, session_id.strip()[:100]
        )

        if language != "eng_Latn":
            answer = translate_text(
                answer, "eng_Latn", language
            )

        return _success({"answer": answer})

    except (MySQLError, DatabaseConfigurationError):
        return _database_error()

    except (URLError, HTTPError, TimeoutError, KeyError, ValueError):
        return _error("Translation service is unavailable. Please try again.", 503)



@app.get("/<path:filename>")
def frontend_file(filename):
    # send_from_directory prevents `..` path traversal outside frontend/.
    return send_from_directory(FRONTEND_DIR, filename)


@app.errorhandler(413)
def request_too_large(_exception):
    return _error("The request is too large.", 413)


@app.errorhandler(500)
def internal_error(_exception):
    return _error("The server could not complete the request.", 500)


@app.errorhandler(404)
def not_found(_exception):
    if request.path.startswith("/api/"):
        return _error("API endpoint not found.", 404)
    return _error("Page or file not found.", 404)


if __name__ == "__main__":
    import os

    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5502"))
    app.run(host=host, port=port, debug=False)
