@echo off
title OneBuk Mission Control Dashboard
cd /d "%~dp0dashboard"
echo ============================================================
echo   OneBuk Mission Control Dashboard
echo   Opening at: http://localhost:8501
echo ============================================================
echo.
python server.py
pause
