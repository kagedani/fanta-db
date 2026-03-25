"""
Fixtures condivise per l'intera test suite.

Il database di test usa SQLite in-memory con StaticPool:
- StaticPool garantisce che tutte le connessioni del pool condividano
  la stessa connessione fisica, rendendo le tabelle visibili a ogni sessione.
- Ogni test riceve una sessione fresca; i dati vengono eliminati dopo ogni test.
"""
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.dependencies import get_db
from app.main import app
from app.models.players_stats import PlayersStats


# ---------------------------------------------------------------------------
# Engine e sessione
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def test_engine():
    """
    Engine SQLite in-memory con StaticPool.
    StaticPool forza il riuso della stessa connessione fisica per tutte le
    operazioni: create_all e db_session vedono lo stesso database in-memory.
    """
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session(test_engine):
    """
    Sessione isolata per singolo test.
    Dopo ogni test cancella tutte le righe (rollback + delete) per garantire
    che il test successivo parta da un DB pulito.
    """
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    session = TestingSession()
    yield session
    session.rollback()
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    session.close()


# ---------------------------------------------------------------------------
# TestClient
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def client(db_session, test_engine):
    """
    TestClient FastAPI con DB SQLite in-memory.
    - Override di get_db per iniettare la sessione di test.
    - Patch di app.main.engine per evitare connessioni PostgreSQL nel lifespan.
    """
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with patch("app.main.engine", test_engine):
        with TestClient(app, raise_server_exceptions=True) as test_client:
            yield test_client
    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Fixture dati — stagione 2425
# ---------------------------------------------------------------------------

@pytest.fixture
def players_2425(db_session) -> list[PlayersStats]:
    """15 giocatori di esempio per la stagione 2425 (tutti i ruoli coperti)."""
    players = [
        # Portieri
        PlayersStats(id=1,  season="2425", role="P", name="Maignan",     team="Milan",    number_of_game_with_vote=35, average_vote=6.8, average_fanta_vote=7.0),
        PlayersStats(id=2,  season="2425", role="P", name="Szczesny",    team="Juventus", number_of_game_with_vote=30, average_vote=6.5, average_fanta_vote=6.8),
        # Difensori
        PlayersStats(id=3,  season="2425", role="D", name="Theo",        team="Milan",    number_of_game_with_vote=30, average_vote=6.5, average_fanta_vote=8.5),
        PlayersStats(id=4,  season="2425", role="D", name="Dimarco",     team="Inter",    number_of_game_with_vote=32, average_vote=6.6, average_fanta_vote=8.0),
        PlayersStats(id=5,  season="2425", role="D", name="Bastoni",     team="Inter",    number_of_game_with_vote=31, average_vote=6.4, average_fanta_vote=6.8),
        PlayersStats(id=6,  season="2425", role="D", name="Bremer",      team="Juventus", number_of_game_with_vote=28, average_vote=6.3, average_fanta_vote=6.5),
        PlayersStats(id=7,  season="2425", role="D", name="Calabria",    team="Milan",    number_of_game_with_vote=25, average_vote=6.2, average_fanta_vote=6.2),
        # Centrocampisti
        PlayersStats(id=8,  season="2425", role="C", name="Barella",     team="Inter",    number_of_game_with_vote=33, average_vote=6.9, average_fanta_vote=8.5),
        PlayersStats(id=9,  season="2425", role="C", name="Koopmeiners", team="Juventus", number_of_game_with_vote=29, average_vote=6.5, average_fanta_vote=8.0),
        PlayersStats(id=10, season="2425", role="C", name="Tonali",      team="Milan",    number_of_game_with_vote=28, average_vote=6.6, average_fanta_vote=7.5),
        PlayersStats(id=11, season="2425", role="C", name="Lobotka",     team="Napoli",   number_of_game_with_vote=30, average_vote=6.7, average_fanta_vote=7.2),
        PlayersStats(id=12, season="2425", role="C", name="Mkhitaryan",  team="Inter",    number_of_game_with_vote=26, average_vote=6.4, average_fanta_vote=7.0),
        # Attaccanti
        PlayersStats(id=13, season="2425", role="A", name="Lautaro",     team="Inter",    number_of_game_with_vote=35, average_vote=7.0, average_fanta_vote=10.5),
        PlayersStats(id=14, season="2425", role="A", name="Leao",        team="Milan",    number_of_game_with_vote=32, average_vote=7.0, average_fanta_vote=9.0),
        PlayersStats(id=15, season="2425", role="A", name="Osimhen",     team="Napoli",   number_of_game_with_vote=20, average_vote=7.2, average_fanta_vote=11.0),
    ]
    db_session.add_all(players)
    db_session.commit()
    return players


@pytest.fixture
def players_2324(db_session) -> list[PlayersStats]:
    """Subset di giocatori per la stagione 2324 (test multi-stagione)."""
    players = [
        PlayersStats(id=1,  season="2324", role="P", name="Maignan",  team="Milan", number_of_game_with_vote=33, average_vote=6.7, average_fanta_vote=6.9),
        PlayersStats(id=13, season="2324", role="A", name="Lautaro",  team="Inter", number_of_game_with_vote=34, average_vote=6.9, average_fanta_vote=10.0),
        PlayersStats(id=14, season="2324", role="A", name="Leao",     team="Milan", number_of_game_with_vote=30, average_vote=6.8, average_fanta_vote=8.5),
    ]
    db_session.add_all(players)
    db_session.commit()
    return players
