"""
ASGI entry point used by the pod's supervisor (`uvicorn server:app` on port 8001).

CampusVerse 3D is a Django project living in /app/campusverse. This file boots Django,
applies migrations, seeds demo data on first start, and serves the whole Django site.
A tiny FastAPI router keeps /api/health for platform probes.
"""
import os
import sys
import threading
from pathlib import Path

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

DJANGO_DIR = ROOT_DIR.parent / "campusverse"
sys.path.insert(0, str(DJANGO_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "campusverse.settings")

import django  # noqa: E402

django.setup()

from django.contrib.staticfiles.handlers import ASGIStaticFilesHandler  # noqa: E402
from django.core.asgi import get_asgi_application  # noqa: E402
from django.core.management import call_command  # noqa: E402


def _bootstrap():
    call_command("migrate", interactive=False, verbosity=0)
    from django.contrib.auth.models import User

    if not User.objects.filter(username="student").exists():
        call_command("seed_campus")


# Run ORM work in a plain thread: uvicorn imports this module inside its event loop.
_t = threading.Thread(target=_bootstrap)
_t.start()
_t.join()

django_app = ASGIStaticFilesHandler(get_asgi_application())

app = FastAPI(title="CampusVerse 3D")
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"message": "CampusVerse 3D is online", "framework": "django"}


@api_router.get("/health")
async def health():
    return {"status": "ok", "app": "CampusVerse 3D"}


app.include_router(api_router)
# Everything outside /api is the Django site (pages, static files, media).
app.mount("/", django_app)
