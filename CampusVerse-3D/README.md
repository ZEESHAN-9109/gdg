# CampusVerse 3D

The application is the **Django project in [`campusverse/`](campusverse/README.md)**. Read that README for the full
file structure, the step-by-step PC setup, demo accounts and the hackathon demo workflow.

Quick start on your PC:
```bash
cd campusverse
python -m venv venv && source venv/bin/activate      # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate && python manage.py seed_campus
python manage.py runserver                            # open http://127.0.0.1:8000
```
Demo logins: `student / Student@123`, `faculty / Faculty@123`, `admin / Admin@123`.

`backend/` and `frontend/` exist only for the hosted Emergent preview: `backend/server.py` boots the same Django
project inside uvicorn, and the Vite dev server in `frontend/` just proxies every request to it. You don't need them locally.
