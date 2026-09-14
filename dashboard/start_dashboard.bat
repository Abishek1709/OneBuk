@echo off
title OneBuk Mission Control Dashboard
cd /d "%~dp0"
echo Starting OneBuk Mission Control Dashboard on http://localhost:8501...
python server.py
pause
