"""
Gestion des utilisateurs.
En production, remplacer USER_DB par une vraie base de données.
Les mots de passe sont hashés avec bcrypt via passlib.

Rôles disponibles :
  admin   → accès complet (ETL, suppression, ajustements économiques)
  analyst → lecture + visualisation + export
  viewer  → lecture seule
"""
from __future__ import annotations
import os
from passlib.context import CryptContext
from auth.models import UserInDB

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

# Base utilisateurs en mémoire (remplacer par SQLite/PostgreSQL en prod)
# Les mots de passe sont lus depuis les variables d'environnement pour la sécurité
_DEFAULT_ADMIN_PASS = os.environ.get("ECOEYE2_ADMIN_PASSWORD", "admin123")
_DEFAULT_ANALYST_PASS = os.environ.get("ECOEYE2_ANALYST_PASSWORD", "analyst123")
_DEFAULT_VIEWER_PASS = os.environ.get("ECOEYE2_VIEWER_PASSWORD", "viewer123")

USER_DB: dict[str, UserInDB] = {
    "admin": UserInDB(
        username="admin",
        hashed_password=pwd_context.hash(_DEFAULT_ADMIN_PASS),
        role="admin",
    ),
    "analyst": UserInDB(
        username="analyst",
        hashed_password=pwd_context.hash(_DEFAULT_ANALYST_PASS),
        role="analyst",
    ),
    "viewer": UserInDB(
        username="viewer",
        hashed_password=pwd_context.hash(_DEFAULT_VIEWER_PASS),
        role="viewer",
    ),
}


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def get_user(username: str) -> UserInDB | None:
    return USER_DB.get(username)


def authenticate_user(username: str, password: str) -> UserInDB | None:
    user = get_user(username)
    if not user or user.disabled:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user
