@echo off
title Vault Breaker Shutdown
echo ===================================================
echo      VAULT BREAKER: STOPPING SERVER & FUNNEL
echo ===================================================
echo.

:: 1. Turn off Tailscale Funnel public access
tailscale funnel off >nul 2>nul
echo [1/2] Disabled Tailscale Funnel.

:: 2. Close the Vault Breaker Server window and stop server.py
taskkill /F /FI "WINDOWTITLE eq Vault Breaker Server*" >nul 2>nul
wmic process where "name='python.exe' and commandline like '%%server.py%%'" call terminate >nul 2>nul
echo [2/2] Stopped Vault Breaker Server.

echo.
echo [DONE] Everything is shut down cleanly.
pause
