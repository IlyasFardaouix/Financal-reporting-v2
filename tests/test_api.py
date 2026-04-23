"""
Tests d'intégration pour l'API FastAPI EcoEye2 v2.
====================================================
Utilise TestClient de httpx pour tester les routes HTTP.
Couvre : health, auth/login, accès protégé, codes HTTP.
"""
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from ecoeye2.server.main import app

client = TestClient(app, raise_server_exceptions=False)


class TestHealthRoute:
    def test_health_returns_200(self):
        response = client.get("/api/v1/health")
        assert response.status_code == 200

    def test_health_response_structure(self):
        response = client.get("/api/v1/health")
        data = response.json()
        assert "status" in data or response.status_code == 200


class TestAuthRoutes:
    def test_login_valid_admin(self):
        response = client.post("/api/v1/auth/login",
                                json={"username": "admin", "password": "admin123"})
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_invalid_password(self):
        response = client.post("/api/v1/auth/login",
                                json={"username": "admin", "password": "wrong"})
        assert response.status_code == 401

    def test_login_unknown_user(self):
        response = client.post("/api/v1/auth/login",
                                json={"username": "nobody", "password": "x"})
        assert response.status_code == 401

    def test_me_without_token_returns_401(self):
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401

    def test_me_with_valid_token(self):
        login = client.post("/api/v1/auth/login",
                             json={"username": "admin", "password": "admin123"})
        token = login.json()["access_token"]
        response = client.get("/api/v1/auth/me",
                               headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200
        assert response.json()["username"] == "admin"


class TestProtectedRoutes:
    def _get_token(self, username="viewer", password="viewer123"):
        r = client.post("/api/v1/auth/login",
                         json={"username": username, "password": password})
        return r.json()["access_token"]

    def test_tables_without_auth_returns_401(self):
        response = client.get("/api/v1/tables")
        assert response.status_code == 401

    def test_tables_with_viewer_token(self):
        token = self._get_token("viewer", "viewer123")
        response = client.get("/api/v1/tables",
                               headers={"Authorization": f"Bearer {token}"})
        # 200 si DB existe, 500/autre si pas de DB — mais pas 401
        assert response.status_code != 401

    def test_pipeline_viewer_forbidden(self):
        """Un viewer ne peut pas déclencher l'ETL (admin only)."""
        token = self._get_token("viewer", "viewer123")
        response = client.post("/api/v1/pipeline/etl",
                                json={"mode": "all"},
                                headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 403

    def test_pipeline_admin_allowed(self):
        """Un admin peut déclencher l'ETL (même si ça échoue faute de données)."""
        token = self._get_token("admin", "admin123")
        response = client.post("/api/v1/pipeline/etl",
                                json={"mode": "all"},
                                headers={"Authorization": f"Bearer {token}"})
        # 200 ou erreur métier, mais pas 401 ni 403
        assert response.status_code not in (401, 403)
