# ACNJ University Website

This project serves the existing ACNJ pages with Flask and answers chatbot questions from the local MySQL database. The original page design, colors, layout, and assets remain in `frontend/`.

## What is connected

- Flask serves the home page and files under `frontend/` at `http://127.0.0.1:5502/`.
- `GET /api/health` checks the MySQL connection.
- `GET /api/courses`, `/api/departments`, `/api/facilities`, `/api/admissions`, and `/api/placements` return database records.
- `POST /api/chat` answers from the existing university tables and records the question and answer in `chat_history`.
- The course explorer and chatbot call Flask on the same local address. No Live Server, CORS, Node backend, external AI API, or external database is used.

The course-level `placement_records` table stores placement rates, student counts, package values, and recruiter names. The chatbot reads that existing table. Sample rows, when used, are explicitly marked as simulated demo data and are never presented as verified university results. The schema also has no faculty roster, syllabus, or examination calendar, so the chatbot says when those details are absent.

## AI and Multilingual Chatbot

- The chatbot uses a local machine-learning intent classification model built with TF-IDF and Logistic Regression.
- Placement predictions use Linear Regression based on historical placement records.
- The multilingual feature uses locally downloaded AI4Bharat IndicTrans2 translation models.
- The translation service runs locally on port `5503`, while the Flask backend runs on port `5502`.
- Users can select from 12 languages: English, Hindi, Marathi, Bengali, Tamil, Telugu, Gujarati, Punjabi, Kannada, Malayalam, Odia, and Urdu.
- User questions are translated into English before chatbot processing, and answers are translated back into the selected language.
- No external AI API is used. Translation and chatbot processing run locally.


## Windows setup

Open PowerShell in this project folder:

```powershell
Set-Location -LiteralPath 'C:\Users\Admin\Downloads\ACNJ-Website-Portable (1)\ACNJ-University-Website'
python --version
python -m venv .venv
\.venv\Scripts\python.exe -m pip install -r backend\data\requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Enter your local MySQL host, database, username, and password in `.env`. Keep `.env` private; it is ignored by Git. A project-root `.env` takes precedence, and the existing `backend/data/.env` is still supported.

### Database setup

The original `database/college_enquiry.sql` contains table-drop commands. **Do not import that original dump directly.** Prepare the safe variant with:

```powershell
\.venv\Scripts\python.exe database\prepare_safe_import.py
```

This creates `database/college_enquiry_safe_import.sql`. It uses `CREATE TABLE IF NOT EXISTS`, skips duplicate seed rows, and omits the dump's plaintext sample admin login. It never drops tables or replaces existing rows. In MySQL Workbench, connect to the intended local server, open the safe file, and run it. The file creates/uses the `college_enquiry` database and contains illustrative sample information. Back up important data before importing; if your existing tables use a different schema, stop and reconcile them first.

`database/schema.sql` is empty. The complete existing table structure and sample rows are in `database/college_enquiry.sql` and the generated safe variant.

If your tables already exist and match the existing schema, do not import anything; point `.env` at them. The app needs read access to the university tables and `INSERT` access to `chat_history`. Use a local account with only those permissions where possible.

### Placement sample data

The live database used for the placement integration contains the existing `placement_records` table and courses. Three clearly labelled sample summary rows have been added to the currently configured database because the table was empty. `database/placement_seed.sql` documents the same safe import for another setup: it adds rows only if that table is empty, finds course IDs by matching existing course names, does not change the schema, and is safe to run again. These examples are fictional and not ACNJ placement results.

`GET /api/placements` returns records from `placement_records` as JSON. Optional filters are `course`, `year`, and `status=DEMO|VERIFIED`. The chatbot reads the same summary records and clearly labels `Simulated` rows.

### Run

```powershell
\.venv\Scripts\python.exe -m backend.data.app
```

Open `http://127.0.0.1:5502/`. The chatbot is at `http://127.0.0.1:5502/chatbot.html`. Press `Ctrl+C` in PowerShell to stop Flask. You can also double-click `start.bat` after installing dependencies.

## Project map

- `frontend/` — existing HTML pages, CSS, JavaScript, and images
- `backend/data/app.py` — Flask routes and static-file serving
- `backend/data/db.py` — environment-based MySQL connection helper
- `backend/data/chatbot.py` — parameterized SQL queries and deterministic answers
- `database/college_enquiry.sql` — original MySQL structure and sample data; inspect before use
- `database/placement_seed.sql` — repeat-safe sample data for the existing course-level placement table
- `database/migrations/20261029_add_placement_opportunities.sql` — optional migration for individual sample job listings; placement summary chatbot does not require this table
- `database/prepare_safe_import.py` — creates the non-destructive import variant
- `database/queries.sql` — existing example queries

The old `backend/data/college-data.json` remains in the project, but the website no longer uses it as chatbot answer data. `server.mjs` is retained as a note for anyone using the old launcher; it no longer serves the site or calls an external AI service.

## Troubleshooting

- If `/api/health` reports rejected credentials, update `DB_USER` and `DB_PASSWORD` in the project-root `.env`; it takes precedence over `backend/data/.env`.
- If the placements API reports a missing table, confirm the configured database has the existing `courses` and `placement_records` tables before running the safe base import.
- If the site loads but data requests fail, compare the existing database tables and columns with the supplied dump and check the MySQL user's permissions.
- Demo opportunities appear after the migration is applied and are clearly labelled. They are synthetic examples, not ACNJ outcomes.
- If the migration runs before the base course sample rows are loaded, it will safely insert no demo rows; run it again after the courses exist.
- The campus photo tour and Google Fonts still use external websites, so those visuals may need internet access.
