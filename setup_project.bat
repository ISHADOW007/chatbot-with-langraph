@echo off
setlocal

cd /d "%~dp0"

echo Creating backend virtual environment...
if not exist "backend\.venv" (
  python -m venv backend\.venv
)

echo Upgrading pip tools...
"backend\.venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 exit /b 1

echo Installing backend dependencies...
"backend\.venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1

echo Installing frontend dependencies...
cd /d "%~dp0\frontend"
call npm install
if errorlevel 1 exit /b 1

cd /d "%~dp0"
echo.
echo Setup complete.
echo.
echo Next steps:
echo   1. Fill in .env using .env.example
echo   2. Run start_backend.bat
echo   3. Run start_frontend.bat
