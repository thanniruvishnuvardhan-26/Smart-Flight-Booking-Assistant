@echo off
setlocal enabledelayedexpansion
title AeroMetrics - Smart Flight Booking Assistant
color 0B

echo ======================================================================
echo        AEROMETRICS - SMART FLIGHT BOOKING ASSISTANT LAUNCHER
echo ======================================================================
echo.

:: 1. Navigate to project root dynamically
cd /d "%~dp0"
echo [*] Project Directory: %CD%

if not exist "%~dp0logs" mkdir "%~dp0logs" >nul 2>&1
set "LOG_FILE=%~dp0logs\startup.log"
echo [STARTUP %DATE% %TIME%] Launcher started > "%LOG_FILE%"

:: 2. Detect Python (py, python, python3)
set "HOST_PYTHON="
for %%P in (py python python3) do (
    if not defined HOST_PYTHON (
        %%P -c "import sys; assert sys.version_info >= (3, 9)" >> "%LOG_FILE%" 2>&1
        if !errorlevel! equ 0 (
            set "HOST_PYTHON=%%P"
        )
    )
)

if not defined HOST_PYTHON (
    echo [ERROR] Python 3.9+ not found on this machine.
    echo Please install Python from https://www.python.org/downloads/ and check "Add Python to PATH".
    pause
    exit /b 1
)
echo [*] Using Python: !HOST_PYTHON!

:: 3. Use host Python if all dependencies are present, otherwise use/create .\venv
set "RUN_PYTHON="
!HOST_PYTHON! -c "import fastapi, uvicorn, pydantic, pandas, joblib, sklearn" >> "%LOG_FILE%" 2>&1
if !errorlevel! equ 0 (
    set "RUN_PYTHON=!HOST_PYTHON!"
    echo [*] Dependencies verified in host Python.
) else (
    set "VENV_PYTHON=%~dp0venv\Scripts\python.exe"
    if not exist "!VENV_PYTHON!" (
        echo [*] Creating virtual environment in .\venv ...
        !HOST_PYTHON! -m venv "%~dp0venv" >> "%LOG_FILE%" 2>&1
        if !errorlevel! neq 0 (
            echo [ERROR] Failed to create virtual environment.
            pause
            exit /b 1
        )
    )
    "!VENV_PYTHON!" -c "import fastapi, uvicorn, pydantic, pandas, joblib, sklearn" >> "%LOG_FILE%" 2>&1
    if !errorlevel! neq 0 (
        echo [*] Installing dependencies from requirements.txt ...
        "!VENV_PYTHON!" -m pip install -r "%~dp0requirements.txt" >> "%LOG_FILE%" 2>&1
        if !errorlevel! neq 0 (
            echo [ERROR] Failed to install dependencies. Check logs\startup.log.
            pause
            exit /b 1
        )
    )
    set "RUN_PYTHON=!VENV_PYTHON!"
    echo [*] Dependencies verified in .\venv.
)

:: 4. Verify ML model exists
if not exist "%~dp0backend\flight_price_rf_pipeline_v2.pkl" (
    echo [ERROR] Model file backend\flight_price_rf_pipeline_v2.pkl not found!
    pause
    exit /b 1
)

:: 5. Free ports 8000 and 5500 if already in use
echo [*] Checking ports 8000 and 5500...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5500 " ^| findstr "LISTENING"') do (
    if not "%%a"=="0" taskkill /F /PID %%a >nul 2>&1
)

:: 6. Start Backend and Frontend servers
echo [1/3] Starting FastAPI Backend on http://127.0.0.1:8000 ...
start "AeroMetrics Backend (FastAPI)" cmd /k "cd /d "%~dp0backend" && !RUN_PYTHON! -m uvicorn main:app --port 8000 --host 127.0.0.1"

echo [2/3] Starting Frontend Server on http://127.0.0.1:5500 ...
start "AeroMetrics Frontend (HTTP)" cmd /k "cd /d "%~dp0frontend" && !RUN_PYTHON! serve.py 5500"

:: 7. Wait for Backend /health
echo [3/3] Waiting for backend health check...
set "READY=0"
for /L %%i in (1,1,15) do (
    if !READY! equ 0 (
        !RUN_PYTHON! -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=1)" >nul 2>&1
        if !errorlevel! equ 0 (
            set "READY=1"
        ) else (
            !RUN_PYTHON! -c "import time; time.sleep(1)"
        )
    )
)

if !READY! equ 1 (
    echo.
    echo ======================================================================
    echo   SUCCESS: AeroMetrics is LIVE!
    echo   Frontend : http://127.0.0.1:5500/index.html
    echo   API Docs : http://127.0.0.1:8000/docs
    echo ======================================================================
    start http://127.0.0.1:5500/index.html
) else (
    echo.
    echo [WARNING] Backend did not respond within 15 seconds. Check the Backend window.
    start http://127.0.0.1:5500/index.html
)

echo.
echo Press any key to close this launcher window...
pause >nul
exit /b 0
