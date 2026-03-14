"""
AMÉLIORATION 4 : Modèles Pydantic pour l'authentification JWT
==============================================================
Définit les schémas de données pour les requêtes et réponses d'auth.
"""
from __future__ import annotations
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int   # secondes


class TokenData(BaseModel):
    username: str | None = None
    role: str = "viewer"


class UserInDB(BaseModel):
    username: str
    hashed_password: str
    role: str = "viewer"       # "admin" | "analyst" | "viewer"
    disabled: bool = False
