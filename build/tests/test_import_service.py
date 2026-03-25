"""Test unitari per app/services/import_service.py.

Le funzioni che effettuano chiamate HTTP a fantacalcio.it vengono mockkate.
"""
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import select

from app.models.players_stats import PlayersStats
from app.services import import_service


# ---------------------------------------------------------------------------
# Helper per creare record di test
# ---------------------------------------------------------------------------

def _make_records(season: str, count: int = 3) -> list[dict]:
    return [
        {
            "id": i,
            "season": season,
            "role": "A",
            "mantra_role": "Pc",
            "name": f"Player{i}",
            "team": "TestFC",
            "number_of_game_with_vote": 30,
            "average_vote": 6.5,
            "average_fanta_vote": 7.5,
            "goal_made": 5,
            "goal_taken": None,
            "penalty_saved": None,
            "penalty_kicked": None,
            "penalty_made": None,
            "penalty_missed": None,
            "assist": 3,
            "yellow_card": 2,
            "red_card": 0,
            "autogol": 0,
        }
        for i in range(1, count + 1)
    ]


# ---------------------------------------------------------------------------
# Test per _upsert_season
# ---------------------------------------------------------------------------

class TestUpsertSeason:
    def test_inserts_records(self, db_session):
        records = _make_records("2425", count=3)
        count = import_service._upsert_season(db_session, "2425", records)
        assert count == 3

    def test_inserted_records_are_queryable(self, db_session):
        records = _make_records("2425", count=3)
        import_service._upsert_season(db_session, "2425", records)

        stmt = select(PlayersStats).where(PlayersStats.season == "2425")
        result = db_session.scalars(stmt).all()
        assert len(result) == 3

    def test_is_idempotent(self, db_session):
        """Chiamare due volte con la stessa stagione non duplica i dati."""
        records = _make_records("2425", count=3)
        import_service._upsert_season(db_session, "2425", records)
        import_service._upsert_season(db_session, "2425", records)

        stmt = select(PlayersStats).where(PlayersStats.season == "2425")
        result = db_session.scalars(stmt).all()
        assert len(result) == 3

    def test_replaces_with_updated_data(self, db_session):
        """Il secondo upsert sovrascrive i dati precedenti."""
        original = _make_records("2425", count=2)
        import_service._upsert_season(db_session, "2425", original)

        updated = _make_records("2425", count=2)
        updated[0]["average_fanta_vote"] = 99.0
        import_service._upsert_season(db_session, "2425", updated)

        stmt = select(PlayersStats).where(PlayersStats.season == "2425", PlayersStats.id == 1)
        player = db_session.scalars(stmt).first()
        assert player.average_fanta_vote == 99.0

    def test_does_not_affect_other_seasons(self, db_session, players_2425):
        """L'upsert della 2324 non cancella i dati della 2425."""
        records_2324 = _make_records("2324", count=2)
        import_service._upsert_season(db_session, "2324", records_2324)

        stmt = select(PlayersStats).where(PlayersStats.season == "2425")
        result_2425 = db_session.scalars(stmt).all()
        assert len(result_2425) == 15


# ---------------------------------------------------------------------------
# Test per import_season (con mock delle chiamate esterne)
# ---------------------------------------------------------------------------

class TestImportSeason:
    def test_invalid_season_raises_value_error(self):
        with pytest.raises(ValueError, match="non configurata"):
            import_service.import_season("9999")

    def test_calls_login_and_logout(self):
        with (
            patch.object(import_service, "_login", return_value="cookie=abc") as mock_login,
            patch.object(import_service, "_download_and_parse_season", return_value=[]),
            patch.object(import_service, "_logout") as mock_logout,
            patch.object(import_service, "SessionLocal") as mock_session_cls,
        ):
            mock_session_cls.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mock_session_cls.return_value.__exit__ = MagicMock(return_value=False)

            import_service.import_season("2425")

        mock_login.assert_called_once()
        mock_logout.assert_called_once_with("cookie=abc")

    def test_logout_called_even_on_error(self):
        with (
            patch.object(import_service, "_login", return_value="cookie=abc"),
            patch.object(import_service, "_download_and_parse_season", side_effect=RuntimeError("download failed")),
            patch.object(import_service, "_logout") as mock_logout,
        ):
            with pytest.raises(RuntimeError):
                import_service.import_season("2425")

        mock_logout.assert_called_once_with("cookie=abc")

    def test_returns_inserted_count(self):
        records = _make_records("2425", count=5)
        with (
            patch.object(import_service, "_login", return_value="cookie=abc"),
            patch.object(import_service, "_download_and_parse_season", return_value=records),
            patch.object(import_service, "_logout"),
            patch.object(import_service, "_upsert_season", return_value=5) as mock_upsert,
            patch.object(import_service, "SessionLocal") as mock_session_cls,
        ):
            mock_db = MagicMock()
            mock_session_cls.return_value.__enter__ = MagicMock(return_value=mock_db)
            mock_session_cls.return_value.__exit__ = MagicMock(return_value=False)
            mock_upsert.return_value = 5

            result = import_service.import_season("2425")

        assert result == 5


# ---------------------------------------------------------------------------
# Test per import_all_seasons (con mock delle chiamate esterne)
# ---------------------------------------------------------------------------

class TestImportAllSeasons:
    def test_returns_dict_with_all_seasons(self):
        with (
            patch.object(import_service, "_login", return_value="cookie=abc"),
            patch.object(import_service, "_download_and_parse_season", return_value=[]),
            patch.object(import_service, "_logout"),
            patch.object(import_service, "_upsert_season", return_value=100),
            patch.object(import_service, "SessionLocal") as mock_session_cls,
        ):
            mock_session_cls.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mock_session_cls.return_value.__exit__ = MagicMock(return_value=False)

            results = import_service.import_all_seasons()

        from app.config import settings
        assert set(results.keys()) == set(settings.fantacalcio_download_config.keys())

    def test_failed_season_returns_minus_one(self):
        def fail_on_2425(season, season_code, cookie):
            if season == "2425":
                raise RuntimeError("download error")
            return []

        with (
            patch.object(import_service, "_login", return_value="cookie=abc"),
            patch.object(import_service, "_download_and_parse_season", side_effect=fail_on_2425),
            patch.object(import_service, "_logout"),
            patch.object(import_service, "_upsert_season", return_value=50),
            patch.object(import_service, "SessionLocal") as mock_session_cls,
        ):
            mock_session_cls.return_value.__enter__ = MagicMock(return_value=MagicMock())
            mock_session_cls.return_value.__exit__ = MagicMock(return_value=False)

            results = import_service.import_all_seasons()

        assert results["2425"] == -1
        # Le altre stagioni devono essere andate a buon fine
        for season, count in results.items():
            if season != "2425":
                assert count == 50

    def test_logout_called_even_if_all_fail(self):
        with (
            patch.object(import_service, "_login", return_value="cookie=abc"),
            patch.object(import_service, "_download_and_parse_season", side_effect=RuntimeError("all failed")),
            patch.object(import_service, "_logout") as mock_logout,
        ):
            import_service.import_all_seasons()

        mock_logout.assert_called_once_with("cookie=abc")
