@echo off
setlocal
echo ==========================================
echo   OneBuk — Laptop Testing (Real AI Mode)
echo ==========================================

:: Move to the project root (up from scripts folder)
cd /d "%~dp0.."

:: Set environment variables
set USE_MOCK_LLM=True
set DEBUG=True

echo.
echo [STEP 1] Starting Backend (Mock Mode)...
start "OneBuk Backend" cmd /k "echo Starting Backend... && cd backend && (if not exist venv\Scripts\python.exe python -m venv venv) && venv\Scripts\python.exe -m pip install -r requirements.txt && venv\Scripts\python.exe main.py"

echo.
echo [STEP 2] Starting Frontend...
start "OneBuk Frontend" cmd /k "echo Starting Frontend... && cd frontend && npm install && npm run dev"

echo.
echo ------------------------------------------
echo SUCCESS: Launch commands sent.
echo.
echo CHECK: You should see TWO new terminal windows open.
echo.
echo Once the Frontend says 'Vite ready', visit:
echo http://localhost:5173
echo ------------------------------------------
echo.
pause
