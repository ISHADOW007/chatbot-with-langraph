@echo off
setlocal

cd /d "%~dp0"

if not exist "backend\.venv\Scripts\python.exe" (
  echo Backend virtual environment not found at backend\.venv
  echo Run setup_project.bat first.
  exit /b 1
)

echo Starting backend on http://127.0.0.1:8010
"backend\.venv\Scripts\python.exe" -m uvicorn backend.main:app --reload --port 8010
