@echo off
title Book Swarm
cd /d %~dp0

echo ===============================
echo   Book Swarm — Starting...
echo ===============================
echo.

REM Check for .env
if not exist .env (
    echo [!] No .env file found — copying from .env.example
    copy .env.example .env >nul
    echo [!] Edit .env with your API key before running.
    echo.
)

echo [*] Starting web server on http://localhost:8000
echo.
start "" http://localhost:8000

uvicorn web.app:app --host 0.0.0.0 --port 8000 --reload

pause
