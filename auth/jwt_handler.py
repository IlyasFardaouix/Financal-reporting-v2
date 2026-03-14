"""
Création et vérification des JWT (JSON Web Tokens).

Algorithme : HS256
Expiration  : configurable via ECOEYE2_JWT_EXPIRE_MINUTES (défaut 480 = 8h)
Secret      : ECOEYE2_JWT_SECRET (OBLIGATOIRE en production)
"""
from __future__ import annotations
import os
from datetime import datetime, timedelta, UTC
from jose import JWTError, jwt
from auth.models import TokenData

# Secret key — en production, définir ECOEYE2_JWT_SECRET dans .env
JWT_SECRET = os.environ.get("ECOEYE2_JWT_SECRET", "changeme-in-production-use-random-32-chars")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.environ.get("ECOEYE2_JWT_EXPIRE_MINUTES", "480"))


def create_access_token(username: str, role: str) -> str:
    """Crée un JWT signé avec username, role et expiration."""
    expire = datetime.now(tz=UTC) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    payload = {
        "sub": username,
        "role": role,
        "exp": expire,
        "iat": datetime.now(tz=UTC),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> TokenData:
    """Décode et vérifie un JWT. Lève JWTError si invalide ou expiré."""
    payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    username: str | None = payload.get("sub")
    role: str = payload.get("role", "viewer")
    if username is None:
        raise JWTError("Token sans sujet (sub)")
    return TokenData(username=username, role=role)
