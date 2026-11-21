@echo off
cd /d "%~dp0digital-twin"
.venv\Scripts\python -m app.main --mode real %*
