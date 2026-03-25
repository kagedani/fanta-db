"""Test di integrazione per GET /api/public/players e /api/public/players/{id}."""
import pytest


class TestListPlayers:
    def test_empty_db_returns_empty_list(self, client):
        response = client.get("/api/public/players")
        assert response.status_code == 200
        assert response.json() == []

    def test_returns_all_players(self, client, players_2425):
        response = client.get("/api/public/players")
        assert response.status_code == 200
        assert len(response.json()) == 15

    def test_filter_by_season(self, client, players_2425, players_2324):
        response = client.get("/api/public/players?season=2324")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert all(p["season"] == "2324" for p in data)

    def test_filter_by_role(self, client, players_2425):
        response = client.get("/api/public/players?season=2425&role=A")
        assert response.status_code == 200
        data = response.json()
        assert all(p["role"] == "A" for p in data)
        assert len(data) == 3

    def test_filter_by_team(self, client, players_2425):
        response = client.get("/api/public/players?team=Inter")
        assert response.status_code == 200
        data = response.json()
        assert all(p["team"] == "Inter" for p in data)

    def test_filter_by_name_partial(self, client, players_2425):
        response = client.get("/api/public/players?name=lauta")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["name"] == "Lautaro"

    def test_pagination_limit(self, client, players_2425):
        response = client.get("/api/public/players?limit=5")
        assert response.status_code == 200
        assert len(response.json()) == 5

    def test_pagination_skip(self, client, players_2425):
        all_resp = client.get("/api/public/players?season=2425").json()
        paginated = client.get("/api/public/players?season=2425&skip=10").json()
        assert len(paginated) == len(all_resp) - 10

    def test_response_schema_has_required_fields(self, client, players_2425):
        response = client.get("/api/public/players?limit=1")
        player = response.json()[0]
        required_fields = {"id", "name", "team", "role", "season", "average_fanta_vote", "number_of_game_with_vote"}
        assert required_fields.issubset(player.keys())

    def test_limit_zero_returns_400(self, client):
        response = client.get("/api/public/players?limit=0")
        assert response.status_code == 422

    def test_limit_above_max_returns_400(self, client):
        response = client.get("/api/public/players?limit=501")
        assert response.status_code == 422


class TestGetPlayerHistory:
    def test_returns_history_across_seasons(self, client, players_2425, players_2324):
        response = client.get("/api/public/players/1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["name"] == "Maignan"
        seasons = [s["season"] for s in data["seasons"]]
        assert "2425" in seasons
        assert "2324" in seasons

    def test_history_seasons_ordered_desc(self, client, players_2425, players_2324):
        response = client.get("/api/public/players/1")
        seasons = [s["season"] for s in response.json()["seasons"]]
        assert seasons == sorted(seasons, reverse=True)

    def test_unknown_player_returns_404(self, client, players_2425):
        response = client.get("/api/public/players/9999")
        assert response.status_code == 404

    def test_history_response_has_full_stats(self, client, players_2425):
        response = client.get("/api/public/players/13")
        data = response.json()
        season_entry = data["seasons"][0]
        stat_fields = {
            "average_vote", "average_fanta_vote", "goal_made",
            "assist", "yellow_card", "red_card",
        }
        assert stat_fields.issubset(season_entry.keys())
