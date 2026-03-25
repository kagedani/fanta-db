"""Test di integrazione per /api/public/seasons e sotto-rotte."""
import pytest


class TestListSeasons:
    def test_empty_db_returns_empty_list(self, client):
        response = client.get("/api/public/seasons")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_available_seasons(self, client, players_2425, players_2324):
        response = client.get("/api/public/seasons")
        assert response.status_code == 200
        data = response.json()
        season_codes = [s["season"] for s in data]
        assert "2425" in season_codes
        assert "2324" in season_codes

    def test_returns_correct_player_counts(self, client, players_2425, players_2324):
        response = client.get("/api/public/seasons")
        data = response.json()
        by_season = {s["season"]: s["total_players"] for s in data}
        assert by_season["2425"] == 15
        assert by_season["2324"] == 3

    def test_seasons_ordered_desc(self, client, players_2425, players_2324):
        response = client.get("/api/public/seasons")
        seasons = [s["season"] for s in response.json()]
        assert seasons == sorted(seasons, reverse=True)


class TestGetRankings:
    def test_returns_players_ordered_by_fanta_vote(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/rankings")
        assert response.status_code == 200
        data = response.json()
        votes = [p["average_fanta_vote"] for p in data if p["average_fanta_vote"] is not None]
        assert votes == sorted(votes, reverse=True)

    def test_filter_by_role(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/rankings?role=C")
        assert response.status_code == 200
        data = response.json()
        assert all(p["role"] == "C" for p in data)

    def test_respects_limit(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/rankings?limit=3")
        assert response.status_code == 200
        assert len(response.json()) == 3

    def test_unknown_season_returns_404(self, client):
        response = client.get("/api/public/seasons/9999/rankings")
        assert response.status_code == 404


class TestGetTeams:
    def test_returns_teams_for_season(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/teams")
        assert response.status_code == 200
        data = response.json()
        assert set(data) == {"Milan", "Inter", "Juventus", "Napoli"}

    def test_teams_ordered_alphabetically(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/teams")
        data = response.json()
        assert data == sorted(data)

    def test_unknown_season_returns_404(self, client):
        response = client.get("/api/public/seasons/9999/teams")
        assert response.status_code == 404


class TestGetIdealFormation:
    def test_default_module_442(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/formations")
        assert response.status_code == 200
        data = response.json()
        assert data["module"] == "4-4-2"
        assert data["season"] == "2425"

    def test_custom_module(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/formations?module=4-3-3")
        assert response.status_code == 200
        data = response.json()
        assert data["module"] == "4-3-3"

    def test_formation_has_correct_roles(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/formations?module=4-4-2")
        data = response.json()
        assert "P" in data["players_by_role"]
        assert "D" in data["players_by_role"]
        assert "C" in data["players_by_role"]
        assert "A" in data["players_by_role"]

    def test_formation_442_slot_counts(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/formations?module=4-4-2")
        roles = response.json()["players_by_role"]
        assert len(roles["P"]) == 1
        assert len(roles["D"]) == 4
        assert len(roles["C"]) == 4
        assert len(roles["A"]) == 2

    def test_player_has_weighted_score(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/formations?module=4-4-2")
        first_attacker = response.json()["players_by_role"]["A"][0]
        assert "weighted_score" in first_attacker
        assert first_attacker["weighted_score"] > 0

    def test_invalid_module_returns_400(self, client, players_2425):
        response = client.get("/api/public/seasons/2425/formations?module=9-9-9")
        assert response.status_code == 400
