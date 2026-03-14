"""
Dépendances FastAPI pour l'authentification et l'autorisation par rôle.

Utilisation dans les routes :
    from auth.dependencies import require_role, get_current_user

    @router.get("/admin-only")
    def admin_endpoint(user: TokenData = Depends(require_role("admin"))):
        ...

    @router.get("/analyst-or-admin")
    def analyst_endpoint(user: TokenData = Depends(require_role("analyst"))):
        ...
"""
from __future__ import annotations
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from auth.jwt_handler import decode_token
from auth.models import TokenData

bearer_scheme = HTTPBearer(auto_error=False)

# Hiérarchie des rôles : admin > analyst > viewer
ROLE_HIERARCHY = {"admin": 3, "analyst": 2, "viewer": 1}


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> TokenData:
    """Extrait et valide le JWT depuis le header Authorization: Bearer <token>."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token d'authentification manquant. Connectez-vous via /api/v1/auth/login",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        token_data = decode_token(credentials.credentials)
        return token_data
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token invalide ou expiré : {e}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


def require_role(minimum_role: str):
    """
    Factory de dépendance pour vérifier le rôle minimum requis.
    Exemple : Depends(require_role("analyst")) autorise analyst et admin.
    """
    def _check(user: TokenData = Depends(get_current_user)) -> TokenData:
        user_level = ROLE_HIERARCHY.get(user.role, 0)
        required_level = ROLE_HIERARCHY.get(minimum_role, 99)
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Accès refusé. Rôle requis : '{minimum_role}', votre rôle : '{user.role}'",
            )
        return user
    return _check
