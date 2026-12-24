@echo off
title Vault Breaker 24/7 Launcher
cd /d "%~dp0"

echo ===================================================
echo      VAULT BREAKER: TAILSCALE FUNNEL LAUNCHER
echo ===================================================
echo.

:: 1. Install / verify Python dependencies (try uv --system first, fallback to pip)
echo [1/3] Checking Python dependencies (Flask, Flask-CORS, Rich)...
where uv >nul 2>nul
if %errorlevel% equ 0 (
    uv pip install -r requirements.txt --system --quiet
    if %errorlevel% neq 0 (
        echo [!] uv failed, falling back to pip...
        pip install -r requirements.txt --quiet
    )
) else (
    pip install -r requirements.txt --quiet
)

:: 2. Compile C engine and start 24/7 Flask server minimized
echo [2/3] Compiling C engine and starting server on port 8000...
where uv >nul 2>nul
if %errorlevel% equ 0 (
    start "Vault Breaker Server" /min cmd /k "uv run --system build.py || python build.py"
) else (
    start "Vault Breaker Server" /min cmd /k "python build.py"
)

:: 3. Enable Tailscale Funnel in the background
echo [3/3] Enabling Tailscale Funnel...
tailscale funnel --bg 8000

echo.
echo [LIVE] Current Funnel Status & Public URLs:
tailscale funnel status
echo.
echo Add /hostjoin for Hosts and /playerjoin for Players!
echo Minimizing launcher in 5 seconds...
timeout /t 5 /nobreak >nul
exit
