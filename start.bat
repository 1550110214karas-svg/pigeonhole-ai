@echo off
chcp 65001 >nul
title Pigeonhole Principle - Smart Learning Tool
color 0A

echo.
echo  ╔══════════════════════════════════════════════╗
echo  ║                                              ║
echo  ║    Pigeonhole Principle Smart Tool           ║
echo  ║    2026 AI Education Case Competition        ║
echo  ║                                              ║
echo  ╚══════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

if not exist "server.py" (
    echo  [ERROR] server.py not found!
    echo  Please make sure all files are in the same folder.
    echo.
    pause
    exit /b 1
)

python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERROR] Python not found!
    echo  Please install Python 3.x
    echo  https://www.python.org/downloads/
    echo  Check "Add Python to PATH" when installing.
    echo.
    pause
    exit /b 1
)

echo  Starting server...
echo  Open your browser: http://localhost:8000/gc.html
echo.
echo  Press Ctrl+C to stop.
echo  ------------------------------------------------

python server.py

if errorlevel 1 (
    echo.
    echo  [ERROR] Server failed to start.
    echo  Check: Python installed? Port 8000 free?
    echo.
)
pause
