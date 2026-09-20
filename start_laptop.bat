@echo off
title OneBuk / IAECLS ? Production Learner Workstation
color 0B
cls
echo ===============================================================================
echo        ONEBUK / IAECLS -- IMMERSIVE ADAPTIVE LEARNING SYSTEM
echo                     Production Learner Workstation
echo ===============================================================================
echo.
echo [*] Checking runtime dependencies...
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [!] Python is not installed or not in PATH.
    pause
    exit /b 1
)
node --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [!] Node.js is not installed or not in PATH.
    pause
    exit /b 1
)

echo [OK] Python and Node.js detected.
echo.
echo [*] Starting OneBuk Backend Server (FastAPI on Port 8000)...
start "OneBuk Backend (FastAPI)" cmd /k "color 0A && cd /d "%~dp0" && python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

timeout /t 3 /nobreak >nul

echo [*] Starting OneBuk Frontend Workstation (Vite on Port 5173)...
start "OneBuk Frontend (Vite)" cmd /k "color 0E && cd /d "%~dp0\OneBuk\frontend" && npm run dev"

timeout /t 4 /nobreak >nul

echo.
echo ===============================================================================
echo  OneBuk is now running!
echo  -----------------------------------------------------------------------------
echo  [Workstation UI] : http://localhost:5173
echo  [API Gateway]    : http://localhost:8000
echo  [Interactive Docs]: http://localhost:8000/docs
echo ===============================================================================
echo.
echo Opening browser to http://localhost:5173 ...
start http://localhost:5173

echo.
echo Press any key to exit this launcher window (servers will remain active in their windows).
pause >nul
