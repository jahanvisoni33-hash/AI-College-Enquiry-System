@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python is required to run the ACNJ Flask website.
  echo Install Python 3.10 or newer, then run the setup commands in README.md.
  pause
  exit /b 1
)
if not exist .venv\Scripts\python.exe (
  echo Project virtual environment not found.
  echo Run: python -m venv .venv
  echo Then install dependencies with:
  echo .venv\Scripts\python.exe -m pip install -r backend\data\requirements.txt
  pause
  exit /b 1
)
echo Starting ACNJ University website with Flask...
echo Keep this window open while using the website.
echo Open http://127.0.0.1:5502/ in your browser.
echo Press Ctrl+C here to stop the website.
echo.
.venv\Scripts\python.exe -m backend.data.app
pause
