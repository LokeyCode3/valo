@echo off
title LockOn Launcher
color 0A

echo.
echo  ========================================
echo       Project LockOn - Launcher
echo  ========================================
echo.

:: ── Find Python ─────────────────────────────
set PY_CMD=
where py >nul 2>&1 && set PY_CMD=py && goto :found_python
where python3 >nul 2>&1 && set PY_CMD=python3 && goto :found_python
where python >nul 2>&1 && set PY_CMD=python && goto :found_python

color 0C
echo.
echo  ERROR: Python is not installed or not in PATH.
echo.
echo  Download Python from https://www.python.org/downloads/
echo  During install, CHECK "Add Python to PATH"
echo.
pause
exit /b 1

:found_python
echo  Found Python: %PY_CMD%

:: ── Config ──────────────────────────────────
set LOCKON_MAC_HOST=192.168.1.8
set LOCKON_MAC_PORT=8000

:: ── Check connection to Mac ─────────────────
echo  [1/4] Checking connection to Mac (%LOCKON_MAC_HOST%)...
ping -n 1 -w 2000 %LOCKON_MAC_HOST% >nul 2>&1
if errorlevel 1 (
    color 0C
    echo.
    echo  ERROR: Cannot reach Mac at %LOCKON_MAC_HOST%
    echo  Make sure both PCs are on the same Wi-Fi.
    echo  If your Mac IP changed, edit this file and
    echo  update LOCKON_MAC_HOST above.
    echo.
    pause
    exit /b 1
)
echo  OK - Mac is reachable

:: ── Open dashboard in browser ───────────────
echo  [2/4] Opening dashboard in browser...
start "" "http://%LOCKON_MAC_HOST%:5174"

:: ── Start the screen capture agent ──────────
echo  [3/4] Starting screen capture agent...
cd /d "%~dp0"
start "LockOn Agent" cmd /k "set LOCKON_MAC_HOST=%LOCKON_MAC_HOST% && set LOCKON_MAC_PORT=%LOCKON_MAC_PORT% && %PY_CMD% agent.py"

:: ── Wait a moment then start overlay ────────
timeout /t 3 /nobreak >nul

echo  [4/4] Starting overlay...
start "LockOn Overlay" cmd /k "set LOCKON_MAC_HOST=%LOCKON_MAC_HOST% && set LOCKON_MAC_PORT=%LOCKON_MAC_PORT% && %PY_CMD% overlay.py"

echo.
echo  ========================================
echo   All running! You can close this window.
echo  ========================================
echo.
echo  Dashboard: http://%LOCKON_MAC_HOST%:5174
echo  Agent:     Streaming screen to Mac
echo  Overlay:   Drawing detections on screen
echo.
echo  Controls:
echo    F5  = Toggle FPS Boost
echo    F9  = Toggle Overlay Visibility
echo    ESC = Exit Overlay
echo.
pause
