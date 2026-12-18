@echo off
title LockOn
color 0A
cd /d "%~dp0"

echo.
echo  ========================================
echo       Project LockOn - Launcher
echo  ========================================
echo.

:: ── Find Python ─────────────────────────────
:: Hardcoded path for this machine first
set "PY=C:\Users\Manoj\AppData\Local\Programs\Python Launcher\py.exe"
if exist "%PY%" goto :ok

:: Fallbacks
set "PY=C:\Windows\py.exe"
if exist "%PY%" goto :ok

for %%P in (py.exe python.exe python3.exe) do (
    for /f "delims=" %%F in ('where %%P 2^>nul') do (
        set "PY=%%F"
        goto :ok
    )
)

for %%V in (312 311 310 39) do (
    set "PY=C:\Users\Manoj\AppData\Local\Programs\Python\Python%%V\python.exe"
    if exist "!PY!" goto :ok
)

color 0C
echo  ERROR: Python not found.
echo  Download from https://www.python.org/downloads/
pause
exit /b 1

:ok
echo  Python: "%PY%"

:: ── Config ──────────────────────────────────
set LOCKON_MAC_HOST=192.168.1.8
set LOCKON_MAC_PORT=8000

:: ── Check Mac ───────────────────────────────
echo  Checking Mac (%LOCKON_MAC_HOST%)...
ping -n 1 -w 2000 %LOCKON_MAC_HOST% >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  ERROR: Cannot reach Mac at %LOCKON_MAC_HOST%
    echo  Same Wi-Fi? Edit this file to change the IP.
    pause
    exit /b 1
)
echo  Mac is reachable.

:: ── Open dashboard ──────────────────────────
start "" "http://%LOCKON_MAC_HOST%:5174"
echo  Dashboard opened in browser.

:: ── Start agent in background ───────────────
echo  Starting agent...
start /b "" "%PY%" agent.py >nul 2>&1
timeout /t 2 /nobreak >nul
echo  Agent running.

:: ── Start overlay (foreground) ──────────────
echo  Starting overlay...
echo.
echo  ========================================
echo   Controls: F5=Boost  F9=Toggle  ESC=Exit
echo  ========================================
echo.
"%PY%" overlay.py

:: ── Overlay closed, clean up ────────────────
echo.
echo  Overlay closed. Shutting down...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im py.exe >nul 2>&1
echo  Done.
timeout /t 2 /nobreak >nul
