"""
Tests unitaires pour le module auth/
======================================
Couvre : hashage des mots de passe, création/décodage JWT,
         authenticate_user, hiérarchie des rôles.
"""
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from auth.users import authenticate_user, verify_password, pwd_context
from auth.jwt_handler import create_access_token, decode_token
from auth.models import TokenData
from jose import JWTError


class TestPasswordHashing:
    def test_valid_password_verifies(self):
        hashed = pwd_context.hash("secret123")
        assert verify_password("secret123", hashed) is True

    def test_wrong_password_fails(self):
        hashed = pwd_context.hash("secret123")
        assert verify_password("wrong", hashed) is False


class TestAuthentication:
    def test_admin_login_succeeds(self):
        user = authenticate_user("admin", "admin123")
        assert user is not None
        assert user.role == "admin"

    def test_wrong_password_returns_none(self):
        user = authenticate_user("admin", "wrongpassword")
        assert user is None

    def test_unknown_user_returns_none(self):
        user = authenticate_user("nobody", "anything")
        assert user is None

    def test_analyst_login_succeeds(self):
        user = authenticate_user("analyst", "analyst123")
        assert user is not None
        assert user.role == "analyst"

    def test_viewer_login_succeeds(self):
        user = authenticate_user("viewer", "viewer123")
        assert user is not None
        assert user.role == "viewer"


class TestJWT:
    def test_token_creation_and_decode(self):
        token = create_access_token("admin", "admin")
        data = decode_token(token)
        assert data.username == "admin"
        assert data.role == "admin"

    def test_invalid_token_raises(self):
        with pytest.raises(JWTError):
            decode_token("invalid.token.here")

    def test_tampered_token_raises(self):
        token = create_access_token("admin", "admin")
        tampered = token[:-5] + "XXXXX"
        with pytest.raises(JWTError):
            decode_token(tampered)

    def test_token_contains_role(self):
        token = create_access_token("viewer", "viewer")
        data = decode_token(token)
        assert data.role == "viewer"


class TestRoleHierarchy:
    def test_admin_above_analyst(self):
        from auth.dependencies import ROLE_HIERARCHY
        assert ROLE_HIERARCHY["admin"] > ROLE_HIERARCHY["analyst"]

    def test_analyst_above_viewer(self):
        from auth.dependencies import ROLE_HIERARCHY
        assert ROLE_HIERARCHY["analyst"] > ROLE_HIERARCHY["viewer"]
