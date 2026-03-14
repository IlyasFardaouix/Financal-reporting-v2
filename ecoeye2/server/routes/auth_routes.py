"""
AMÉLIORATION 4 : Routes d'authentification JWT
================================================
POST /api/v1/auth/login  → retourne access_token JWT
GET  /api/v1/auth/me     → retourne l'utilisateur courant
POST /api/v1/auth/logout → (stateless JWT : invalider côté client)
"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException, status, Depends
from auth.models import LoginRequest, TokenResponse, TokenData
from auth.users import authenticate_user
from auth.jwt_handler import create_access_token, JWT_EXPIRE_MINUTES
from auth.dependencies import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest):
    """
    Authentifie un utilisateur et retourne un JWT.

    Exemple de requête :
        POST /api/v1/auth/login
        {"username": "admin", "password": "admin123"}

    Réponse :
        {"access_token": "eyJ...", "token_type": "bearer", "expires_in": 28800}
    """
    user = authenticate_user(body.username, body.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identifiants incorrects",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(user.username, user.role)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=JWT_EXPIRE_MINUTES * 60,
    )


@router.get("/me")
def get_me(current_user: TokenData = Depends(get_current_user)):
    """Retourne les informations de l'utilisateur authentifié."""
    return {"username": current_user.username, "role": current_user.role}


@router.post("/logout")
def logout():
    """
    JWT est stateless : l'invalidation se fait côté client en supprimant le token.
    En production, implémenter une liste noire (Redis) pour les tokens révoqués.
    """
    return {"message": "Déconnexion effectuée. Supprimez le token côté client."}
