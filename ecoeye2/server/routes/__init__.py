"""
Routeur API EcoEye2 v2.

CHANGEMENTS v2 :
- Routes d'authentification JWT ajoutées (/auth/login, /auth/me, /auth/logout)
- Dépendance require_role() intégrée sur les routes sensibles (admin)
- Conservation de la compatibilité avec l'ancien X-Api-Key (fallback optionnel)
"""
from fastapi import APIRouter, Depends
from ecoeye2.server.routes import analytics, econ_routes, health, pipeline, reporting, tables, uploads
from ecoeye2.server.routes.auth_routes import router as auth_router
from auth.dependencies import require_role

api_router = APIRouter(prefix="/api/v1")

# Routes publiques
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth_router)

# Routes accessibles à tout utilisateur authentifié (viewer+)
_read_only = APIRouter(dependencies=[Depends(require_role("viewer"))])
_read_only.include_router(analytics.router, tags=["analytics"])
_read_only.include_router(reporting.router, tags=["reporting"])
_read_only.include_router(tables.router, tags=["tables"])
api_router.include_router(_read_only)

# Routes réservées aux analystes et admins (analyst+)
_analyst = APIRouter(dependencies=[Depends(require_role("analyst"))])
_analyst.include_router(econ_routes.router, tags=["econ"])
api_router.include_router(_analyst)

# Routes réservées aux admins uniquement
_admin = APIRouter(dependencies=[Depends(require_role("admin"))])
_admin.include_router(uploads.router, tags=["uploads"])
_admin.include_router(pipeline.router, tags=["pipeline"])
api_router.include_router(_admin)
