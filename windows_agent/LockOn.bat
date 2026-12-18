@echo off
title LockOn
color 0A
cd /d "%~dp0"

echo.
echo  ========================================
echo       Project LockOn - Launcher
echo  ========================================
echo.

set LOCKON_MAC_HOST=192.168.1.8
set LOCKON_MAC_PORT=8000

echo  Checking Mac (%LOCKON_MAC_HOST%)...
ping -n 1 -w 2000 %LOCKON_MAC_HOST% >nul 2>&1
if errorlevel 1 (
    color 0C
    echo  ERROR: Cannot reach Mac at %LOCKON_MAC_HOST%
    pause
    exit /b 1
)
echo  Mac is reachable.

start "" "http://%LOCKON_MAC_HOST%:5174"
echo  Dashboard opened.

echo  Starting agent...
start /b powershell -WindowStyle Hidden -Command "$env:LOCKON_MAC_HOST='%LOCKON_MAC_HOST%'; $env:LOCKON_MAC_PORT='%LOCKON_MAC_PORT%'; py agent.py"
timeout /t 2 /nobreak >nul
echo  Agent running.

echo  Starting overlay...
echo.
echo  ========================================
echo   Controls: F5=Boost  F9=Toggle  ESC=Exit
echo  ========================================
echo.
powershell -Command "$env:LOCKON_MAC_HOST='%LOCKON_MAC_HOST%'; $env:LOCKON_MAC_PORT='%LOCKON_MAC_PORT%'; py overlay.py"

echo.
echo  Overlay closed. Shutting down...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im py.exe >nul 2>&1
echo  Done.
timeout /t 2 /nobreak >nul
