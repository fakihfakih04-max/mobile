@echo off
cd /d "%~dp0"
echo Starting SIF Mobile & Computer on port 8017...
where py >nul 2>nul
if %errorlevel%==0 (
  py -m pip install -r requirements.txt
  py -m uvicorn backend.main:app --host 0.0.0.0 --port 8017
) else (
  python -m pip install -r requirements.txt
  python -m uvicorn backend.main:app --host 0.0.0.0 --port 8017
)
pause
