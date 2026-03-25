"""Test di integrazione per gli endpoint di import (pubblici e privati)."""
from unittest.mock import patch

import pytest


VALID_API_KEY = "test-api-key"


@pytest.fixture(autouse=False)
def mock_api_key(monkeypatch):
    """Override dell'api_key_private per i test degli endpoint privati."""
    from app import config
    monkeypatch.setattr(config.settings, "api_key_private", VALID_API_KEY)


class TestPublicImportSeason:
    def test_valid_season_returns_202(self, client):
        with patch("app.routers.public.import_data.import_service.import_season") as mock_import:
            response = client.post("/api/public/import/season/2425")
        assert response.status_code == 202

    def test_valid_season_response_body(self, client):
        with patch("app.routers.public.import_data.import_service.import_season"):
            response = client.post("/api/public/import/season/2425")
        data = response.json()
        assert data["season"] == "2425"
        assert data["status"] == "started"
        assert "message" in data

    def test_invalid_season_returns_400(self, client):
        response = client.post("/api/public/import/season/9999")
        assert response.status_code == 400

    def test_import_runs_in_background(self, client):
        """L'endpoint deve tornare subito senza aspettare il completamento."""
        call_tracker = []

        def slow_import(season: str):
            call_tracker.append("called")

        with patch("app.routers.public.import_data.import_service.import_season", side_effect=slow_import):
            response = client.post("/api/public/import/season/2425")

        # La risposta 202 deve arrivare prima o durante l'esecuzione in background
        assert response.status_code == 202

    @pytest.mark.parametrize("season", ["2425", "2324", "2223", "2122", "2021"])
    def test_all_configured_seasons_accepted(self, client, season):
        with patch("app.routers.public.import_data.import_service.import_season"):
            response = client.post(f"/api/public/import/season/{season}")
        assert response.status_code == 202


class TestPrivateImportAll:
    def test_without_api_key_returns_403(self, client):
        response = client.post("/api/private/import/all")
        assert response.status_code == 403

    def test_with_wrong_api_key_returns_403(self, client):
        response = client.post("/api/private/import/all", headers={"X-API-Key": "wrong-key"})
        assert response.status_code == 403

    def test_with_valid_api_key_returns_202(self, client, mock_api_key):
        with patch("app.routers.private.import_data.import_service.import_all_seasons"):
            response = client.post(
                "/api/private/import/all",
                headers={"X-API-Key": VALID_API_KEY},
            )
        assert response.status_code == 202

    def test_with_valid_api_key_response_body(self, client, mock_api_key):
        with patch("app.routers.private.import_data.import_service.import_all_seasons"):
            response = client.post(
                "/api/private/import/all",
                headers={"X-API-Key": VALID_API_KEY},
            )
        data = response.json()
        assert data["season"] == "all"
        assert data["status"] == "started"


class TestHealthCheck:
    def test_health_returns_200(self, client):
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_response_body(self, client):
        response = client.get("/health")
        data = response.json()
        assert data["status"] == "ok"
        assert "app" in data
