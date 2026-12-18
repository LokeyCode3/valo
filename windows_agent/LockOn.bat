@echo off
title LockOn
color 0A
cd /d "%~dp0"

echo.
echo  ========================================
echo       Project LockOn - Launcher
echo  ========================================
echo.

:: ── Find Python (try every possible way) ────
set PY=

py --version >nul 2>&1 && (set PY=py& goto :ok)
python --version >nul 2>&1 && (set PY=python& goto :ok)
python3 --version >nul 2>&1 && (set PY=python3& goto :ok)

if exist "C:\Windows\py.exe" (set PY=C:\Windows\py.exe& goto :ok)
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (set PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe& goto :ok)
if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (set PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe& goto :ok)
if exist "%LOCALAPPDATA%\Programs\Python\Python310\python.exe" (set PY=%LOCALAPPDATA%\Programs\Python\Python310\python.exe& goto :ok)
if exist "C:\Python312\python.exe" (set PY=C:\Python312\python.exe& goto :ok)
if exist "C:\Python311\python.exe" (set PY=C:\Python311\python.exe& goto :ok)
if exist "C:\Python310\python.exe" (set PY=C:\Python310\python.exe& goto :ok)

color 0C
echo  ERROR: Python not found anywhere.
echo  Download from https://www.python.org/downloads/
echo  CHECK "Add Python to PATH" during install.
pause
exit /b 1

:ok
echo  Python: %PY%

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
start /b "" %PY% agent.py >nul 2>&1
timeout /t 2 /nobreak >nul
echo  Agent running.

:: ── Start overlay (foreground) ──────────────
echo  Starting overlay...
echo.
echo  ========================================
echo   Controls: F5=Boost  F9=Toggle  ESC=Exit
echo  ========================================
echo.
%PY% overlay.py

:: ── Overlay closed, clean up ────────────────
echo.
echo  Overlay closed. Shutting down...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im py.exe >nul 2>&1
echo  Done.
timeout /t 2 /nobreak >nul
