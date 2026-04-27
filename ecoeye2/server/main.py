"""
EcoEye2 FastAPI — point d'entrée v2.

CHANGEMENTS v2 :
- Authentification JWT intégrée (remplace X-Api-Key optionnel)
- CORS configurable via variable d'environnement ECOEYE2_CORS_ORIGINS
- Middleware de logging des requêtes ajouté
"""
from __future__ import annotations
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT / ".env")

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ecoeye2.server.routes import api_router

logger = logging.getLogger(__name__)
STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_HTML = STATIC_DIR / "index.html"

app = FastAPI(
    title="EcoEye2",
    version="2.0.0",
    description=(
        "Financial ETL, ajustements économiques et visualisation. "
        "Authentification : POST /api/v1/auth/login pour obtenir un Bearer token."
    ),
    openapi_tags=[
        {"name": "auth",      "description": "Authentification JWT"},
        {"name": "health",    "description": "Santé de l'API"},
        {"name": "uploads",   "description": "Upload de fichiers Excel (admin)"},
        {"name": "pipeline",  "description": "Déclenchement ETL et écon (admin)"},
        {"name": "tables",    "description": "Exploration et édition des données"},
        {"name": "analytics", "description": "Séries temporelles nominal/réel"},
        {"name": "reporting", "description": "KPIs et classements"},
        {"name": "econ",      "description": "Indicateurs macroéconomiques"},
    ],
)

# CORS configurable via env (liste séparée par virgules)
_cors_origins_env = os.environ.get(
    "ECOEYE2_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
)
_cors_origins = [o.strip() for o in _cors_origins_env.split(",") if o.strip()]
logger.info("CORS allowed origins: %s", _cors_origins)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware : log chaque requête avec méthode, path et durée."""
    start = time.time()
    response = await call_next(request)
    duration_ms = (time.time() - start) * 1000
    logger.info(
        "%s %s → %d (%.1fms)",
        request.method, request.url.path, response.status_code, duration_ms
    )
    return response


app.include_router(api_router)

_assets = STATIC_DIR / "assets"
if _assets.is_dir():
    app.mount("/assets", StaticFiles(directory=_assets), name="assets")


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    ico = STATIC_DIR / "favicon.ico"
    if ico.is_file():
        return FileResponse(ico)
    from fastapi.responses import Response
    return Response(status_code=204)


@app.get("/", include_in_schema=False)
def root_index():
    if INDEX_HTML.is_file():
        return FileResponse(INDEX_HTML)
    return {
        "app": "EcoEye2 v2",
        "auth": "POST /api/v1/auth/login avec {username, password}",
        "docs": "/docs",
    }


@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    from fastapi import HTTPException
    if full_path.startswith("api") or full_path.startswith("assets"):
        raise HTTPException(status_code=404)
    if INDEX_HTML.is_file():
        return FileResponse(INDEX_HTML)
    raise HTTPException(status_code=404)
