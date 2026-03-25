"""Test unitari per app/services/player_service.py."""
import pytest

from app.services import player_service


class TestGetPlayers:
    def test_returns_all_without_filters(self, db_session, players_2425):
        result = player_service.get_players(db_session)
        assert len(result) == 15

    def test_filter_by_season(self, db_session, players_2425, players_2324):
        result = player_service.get_players(db_session, season="2324")
        assert all(p.season == "2324" for p in result)
        assert len(result) == 3

    def test_filter_by_role(self, db_session, players_2425):
        result = player_service.get_players(db_session, season="2425", role="A")
        assert all(p.role == "A" for p in result)
        assert len(result) == 3

    def test_filter_by_team(self, db_session, players_2425):
        result = player_service.get_players(db_session, team="Milan")
        assert all("Milan" in p.team for p in result)

    def test_filter_by_name_partial(self, db_session, players_2425):
        result = player_service.get_players(db_session, name="aut")
        assert len(result) == 1
        assert result[0].name == "Lautaro"

    def test_filter_by_name_case_insensitive(self, db_session, players_2425):
        result = player_service.get_players(db_session, name="LEAO")
        assert len(result) == 1
        assert result[0].name == "Leao"

    def test_pagination_skip(self, db_session, players_2425):
        all_players = player_service.get_players(db_session, season="2425")
        paginated = player_service.get_players(db_session, season="2425", skip=5)
        assert len(paginated) == len(all_players) - 5

    def test_pagination_limit(self, db_session, players_2425):
        result = player_service.get_players(db_session, season="2425", limit=3)
        assert len(result) == 3

    def test_ordered_by_fanta_vote_desc(self, db_session, players_2425):
        result = player_service.get_players(db_session, season="2425", role="A")
        votes = [p.average_fanta_vote for p in result if p.average_fanta_vote is not None]
        assert votes == sorted(votes, reverse=True)

    def test_returns_empty_for_unknown_season(self, db_session, players_2425):
        result = player_service.get_players(db_session, season="9999")
        assert result == []


class TestGetPlayerHistory:
    def test_returns_all_seasons_for_player(self, db_session, players_2425, players_2324):
        result = player_service.get_player_history(db_session, player_id=1)
        seasons = [p.season for p in result]
        assert "2425" in seasons
        assert "2324" in seasons

    def test_ordered_by_season_desc(self, db_session, players_2425, players_2324):
        result = player_service.get_player_history(db_session, player_id=1)
        seasons = [p.season for p in result]
        assert seasons == sorted(seasons, reverse=True)

    def test_returns_empty_for_unknown_player(self, db_session, players_2425):
        result = player_service.get_player_history(db_session, player_id=9999)
        assert result == []


class TestGetSeasons:
    def test_returns_distinct_seasons(self, db_session, players_2425, players_2324):
        result = player_service.get_seasons(db_session)
        assert set(result) == {"2425", "2324"}

    def test_ordered_desc(self, db_session, players_2425, players_2324):
        result = player_service.get_seasons(db_session)
        assert result == sorted(result, reverse=True)

    def test_returns_empty_when_no_data(self, db_session):
        result = player_service.get_seasons(db_session)
        assert result == []


class TestGetTeams:
    def test_returns_distinct_teams(self, db_session, players_2425):
        result = player_service.get_teams(db_session)
        assert set(result) == {"Milan", "Inter", "Juventus", "Napoli"}

    def test_filter_by_season(self, db_session, players_2425, players_2324):
        result = player_service.get_teams(db_session, season="2324")
        assert set(result) == {"Milan", "Inter"}

    def test_ordered_alphabetically(self, db_session, players_2425):
        result = player_service.get_teams(db_session)
        assert result == sorted(result)


class TestGetRankings:
    def test_returns_players_ordered_by_fanta_vote(self, db_session, players_2425):
        result = player_service.get_rankings(db_session, season="2425")
        votes = [p.average_fanta_vote for p in result if p.average_fanta_vote]
        assert votes == sorted(votes, reverse=True)

    def test_excludes_players_with_zero_games(self, db_session):
        from app.models.players_stats import PlayersStats
        player_no_games = PlayersStats(
            id=99, season="2425", role="A", name="Benched", team="Roma",
            number_of_game_with_vote=0, average_fanta_vote=9.0,
        )
        db_session.add(player_no_games)
        db_session.commit()
        result = player_service.get_rankings(db_session, season="2425")
        assert all(p.name != "Benched" for p in result)

    def test_filter_by_role(self, db_session, players_2425):
        result = player_service.get_rankings(db_session, season="2425", role="C")
        assert all(p.role == "C" for p in result)

    def test_respects_limit(self, db_session, players_2425):
        result = player_service.get_rankings(db_session, season="2425", limit=3)
        assert len(result) == 3


class TestCountSeasonPlayers:
    def test_correct_count(self, db_session, players_2425):
        result = player_service.count_season_players(db_session, season="2425")
        assert result == 15

    def test_zero_for_unknown_season(self, db_session, players_2425):
        result = player_service.count_season_players(db_session, season="9999")
        assert result == 0
