import logging
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.players_stats import PlayersStats
from app.schemas.season import FormationPlayerResponse, FormationResponse

logger = logging.getLogger(__name__)

TOTAL_SEASON_GAMES = 38

SUPPORTED_MODULES: dict[str, dict[str, int]] = {
    "4-4-2":   {"P": 1, "D": 4, "C": 4, "A": 2},
    "4-3-3":   {"P": 1, "D": 4, "C": 3, "A": 3},
    "3-5-2":   {"P": 1, "D": 3, "C": 5, "A": 2},
    "3-4-3":   {"P": 1, "D": 3, "C": 4, "A": 3},
    "5-3-2":   {"P": 1, "D": 5, "C": 3, "A": 2},
    "4-5-1":   {"P": 1, "D": 4, "C": 5, "A": 1},
    "5-4-1":   {"P": 1, "D": 5, "C": 4, "A": 1},
    "4-2-3-1": {"P": 1, "D": 4, "C": 5, "A": 1},
}


def get_supported_modules() -> list[str]:
    return list(SUPPORTED_MODULES.keys())


def _weighted_score(player: PlayersStats) -> float:
    """Punteggio pesato: media fanta * (partite_votate / totale_partite_stagione)."""
    if not player.average_fanta_vote or not player.number_of_game_with_vote:
        return 0.0
    return player.average_fanta_vote * (player.number_of_game_with_vote / TOTAL_SEASON_GAMES)


def get_ideal_formation(db: Session, season: str, module: str) -> FormationResponse:
    if module not in SUPPORTED_MODULES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Modulo '{module}' non supportato. Disponibili: {get_supported_modules()}",
        )

    slots = SUPPORTED_MODULES[module]
    players_by_role: dict[str, list[FormationPlayerResponse]] = {}

    for role, count in slots.items():
        stmt = (
            select(PlayersStats)
            .where(PlayersStats.season == season, PlayersStats.role == role)
            .where(PlayersStats.number_of_game_with_vote > 0)
            .order_by(
                (PlayersStats.average_fanta_vote * PlayersStats.number_of_game_with_vote).desc().nulls_last()
            )
            .limit(count)
        )
        players = db.scalars(stmt).all()
        players_by_role[role] = [
            FormationPlayerResponse(
                id=p.id,
                name=p.name,
                team=p.team,
                role=p.role,
                mantra_role=p.mantra_role,
                number_of_game_with_vote=p.number_of_game_with_vote,
                average_vote=p.average_vote,
                average_fanta_vote=p.average_fanta_vote,
                weighted_score=round(_weighted_score(p), 3),
            )
            for p in players
        ]
        logger.debug(f"Formation {module} season {season}: role {role} → {len(players)} players selected")

    return FormationResponse(season=season, module=module, players_by_role=players_by_role)
