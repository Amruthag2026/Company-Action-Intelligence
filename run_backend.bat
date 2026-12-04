@echo off
REM One-click backend start for Windows. Run from the project folder (double-click or: .\run_backend.bat)
cd /d "%~dp0backend"
if not exist .venv\Scripts\python.exe python -m venv .venv
if not exist .env copy .env.example .env
.venv\Scripts\python -m pip install -q -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
