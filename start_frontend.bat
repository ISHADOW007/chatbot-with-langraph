@echo off
setlocal

cd /d "%~dp0\frontend"

if not exist "node_modules" (
  echo Frontend dependencies not found. Installing...
  call npm install
  if errorlevel 1 exit /b 1
)

echo Starting frontend on http://localhost:5173
call npm run dev
