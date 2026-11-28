@echo off
REM ==========================================================
REM  CampusVerse 3D - one-click setup + run for Windows
REM  Double-click this file, or run it from Command Prompt
REM  inside the campusverse folder (the one with manage.py).
REM ==========================================================
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.10-3.13 from https://www.python.org/downloads/
  echo         and tick "Add python.exe to PATH" during installation.
  pause
  exit /b 1
)

if not exist venv (
  echo [1/5] Creating virtual environment...
  python -m venv venv || goto :fail
)

echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat || goto :fail

echo [3/5] Installing packages from requirements.txt...
python -m pip install --upgrade pip || goto :fail
pip install -r requirements.txt || goto :fail

echo [4/5] Creating database and loading demo data...
python manage.py migrate || goto :fail
python manage.py seed_campus || goto :fail

echo [5/5] Starting server at http://127.0.0.1:8000  (press CTRL+C to stop)
echo Demo logins: student / Student@123   faculty / Faculty@123   admin / Admin@123
start "" http://127.0.0.1:8000/
python manage.py runserver
goto :eof

:fail
echo [ERROR] Setup failed - read the message above, then see README section "Troubleshooting".
pause
exit /b 1
