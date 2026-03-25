"""Test unitari per app/services/formation_service.py."""
import pytest

from app.services import formation_service
from app.services.formation_service import SUPPORTED_MODULES, _weighted_score


class TestWeightedScore:
    def test_full_season_returns_fanta_vote(self):
        from app.models.players_stats import PlayersStats
        player = PlayersStats(
            id=1, season="2425", role="A", name="X", team="Y",
            number_of_game_with_vote=38, average_fanta_vote=10.0,
        )
        assert _weighted_score(player) == pytest.approx(10.0)

    def test_half_season_halves_score(self):
        from app.models.players_stats import PlayersStats
        player = PlayersStats(
            id=1, season="2425", role="A", name="X", team="Y",
            number_of_game_with_vote=19, average_fanta_vote=10.0,
        )
        assert _weighted_score(player) == pytest.approx(5.0)

    def test_zero_games_returns_zero(self):
        from app.models.players_stats import PlayersStats
        player = PlayersStats(
            id=1, season="2425", role="A", name="X", team="Y",
            number_of_game_with_vote=0, average_fanta_vote=9.0,
        )
        assert _weighted_score(player) == 0.0

    def test_no_fanta_vote_returns_zero(self):
        from app.models.players_stats import PlayersStats
        player = PlayersStats(
            id=1, season="2425", role="A", name="X", team="Y",
            number_of_game_with_vote=30, average_fanta_vote=None,
        )
        assert _weighted_score(player) == 0.0


class TestGetSupportedModules:
    def test_returns_list(self):
        modules = formation_service.get_supported_modules()
        assert isinstance(modules, list)
        assert len(modules) > 0

    def test_contains_common_modules(self):
        modules = formation_service.get_supported_modules()
        assert "4-4-2" in modules
        assert "4-3-3" in modules
        assert "3-5-2" in modules


class TestGetIdealFormation:
    def test_442_returns_correct_counts(self, db_session, players_2425):
        result = formation_service.get_ideal_formation(db_session, season="2425", module="4-4-2")
        assert len(result.players_by_role["P"]) == 1
        assert len(result.players_by_role["D"]) == 4
        assert len(result.players_by_role["C"]) == 4
        assert len(result.players_by_role["A"]) == 2

    def test_433_returns_correct_counts(self, db_session, players_2425):
        result = formation_service.get_ideal_formation(db_session, season="2425", module="4-3-3")
        assert len(result.players_by_role["D"]) == 4
        assert len(result.players_by_role["C"]) == 3
        assert len(result.players_by_role["A"]) == 3

    def test_352_returns_correct_counts(self, db_session, players_2425):
        result = formation_service.get_ideal_formation(db_session, season="2425", module="3-5-2")
        assert len(result.players_by_role["D"]) == 3
        assert len(result.players_by_role["C"]) == 5
        assert len(result.players_by_role["A"]) == 2

    def test_response_has_correct_season_and_module(self, db_session, players_2425):
        result = formation_service.get_ideal_formation(db_session, season="2425", module="4-4-2")
        assert result.season == "2425"
        assert result.module == "4-4-2"

    def test_attackers_ordered_by_weighted_score(self, db_session, players_2425):
        result = formation_service.get_ideal_formation(db_session, season="2425", module="4-3-3")
        attackers = result.players_by_role["A"]
        scores = [a.weighted_score for a in attackers]
        assert scores == sorted(scores, reverse=True)

    def test_best_goalkeeper_selected(self, db_session, players_2425):
        result = formation_service.get_ideal_formation(db_session, season="2425", module="4-4-2")
        gk = result.players_by_role["P"][0]
        # Maignan ha score più alto (7.0 * 35/38) vs Szczesny (6.8 * 30/38)
        assert gk.name == "Maignan"

    def test_invalid_module_raises_http_exception(self, db_session, players_2425):
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            formation_service.get_ideal_formation(db_session, season="2425", module="9-9-9")
        assert exc_info.value.status_code == 400

    def test_players_with_zero_games_excluded(self, db_session):
        from app.models.players_stats import PlayersStats
        # Solo giocatori con 0 partite
        player = PlayersStats(
            id=99, season="2425", role="A", name="Ghost", team="Roma",
            number_of_game_with_vote=0, average_fanta_vote=15.0,
        )
        db_session.add(player)
        db_session.commit()
        result = formation_service.get_ideal_formation(db_session, season="2425", module="4-4-2")
        attacker_names = [a.name for a in result.players_by_role["A"]]
        assert "Ghost" not in attacker_names

    @pytest.mark.parametrize("module", list(SUPPORTED_MODULES.keys()))
    def test_all_modules_run_without_error(self, db_session, players_2425, module):
        result = formation_service.get_ideal_formation(db_session, season="2425", module=module)
        assert result.module == module
