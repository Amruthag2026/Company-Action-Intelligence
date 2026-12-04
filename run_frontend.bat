@echo off
REM One-click frontend start for Windows
cd /d "%~dp0frontend"
if not exist node_modules call npm install
call npm run dev
