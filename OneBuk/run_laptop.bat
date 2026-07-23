@echo off
setlocal

echo.
echo ============================================================
echo   OneBuk: Learner Narrative Engine (Gemma 3 1B)
echo ============================================================
echo.

:: 1. Check for Ollama (Recommended for Laptop)
echo Checking for Ollama...
curl -s http://localhost:11434/api/tags > nul
if %ERRORLEVEL% equ 0 (
    echo [OK] Ollama detected. Using 'gemma3:1b' for inference.
) else (
    echo [!] Ollama not running. 
    echo Please run 'ollama run gemma3:1b' in another terminal for best performance.
    echo System will fallback to local GGUF or Mock mode.
)

:: 2. Start Backend
cd backend
if not exist venv (
    echo [!] Virtual environment not found. Please run setup first.
    exit /b 1
)

echo.
echo [1/2] Starting Backend Server...
start "OneBuk Backend" cmd /c "venv\Scripts\activate && python main.py"

:: 3. Start Frontend
cd ../frontend
echo [2/2] Starting Frontend Development Server...
start "OneBuk Frontend" cmd /c "npm run dev"

echo.
echo OneBuk is launching! 
echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000
echo.
pause
