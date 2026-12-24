@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 py -3.12 -m venv .venv
)
call ".venv\Scripts\activate.bat"
python -m pip install -r backend\requirements.txt
python scripts\generate_demo_data.py
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
pause
