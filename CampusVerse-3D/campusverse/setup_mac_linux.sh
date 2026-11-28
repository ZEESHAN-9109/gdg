#!/usr/bin/env bash
# ==========================================================
#  CampusVerse 3D - one-command setup + run for macOS / Linux
#  Usage (inside the campusverse folder):  bash setup_mac_linux.sh
# ==========================================================
set -e
cd "$(dirname "$0")"

PY=python3
command -v $PY >/dev/null 2>&1 || PY=python
command -v $PY >/dev/null 2>&1 || { echo "[ERROR] Python 3.10-3.13 not found. Install it from https://www.python.org/downloads/"; exit 1; }

if [ ! -d venv ]; then
  echo "[1/5] Creating virtual environment..."
  $PY -m venv venv || { echo "[ERROR] On Ubuntu/Debian run: sudo apt install python3-venv"; exit 1; }
fi

echo "[2/5] Activating virtual environment..."
source venv/bin/activate

echo "[3/5] Installing packages from requirements.txt..."
python -m pip install --upgrade pip
pip install -r requirements.txt

echo "[4/5] Creating database and loading demo data..."
python manage.py migrate
python manage.py seed_campus

echo "[5/5] Starting server at http://127.0.0.1:8000  (press CTRL+C to stop)"
echo "Demo logins: student / Student@123   faculty / Faculty@123   admin / Admin@123"
python manage.py runserver
