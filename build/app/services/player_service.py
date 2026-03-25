import logging
from sqlalchemy import select, func, distinct
from sqlalchemy.orm import Session

from app.models.players_stats import PlayersStats

logger = logging.getLogger(__name__)


def get_players(
    db: Session,
    season: str | None = None,
    role: str | None = None,
    team: str | None = None,
    name: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[PlayersStats]:
    stmt = select(PlayersStats)
    if season:
        stmt = stmt.where(PlayersStats.season == season)
    if role:
        stmt = stmt.where(PlayersStats.role == role.upper())
    if team:
        stmt = stmt.where(PlayersStats.team.ilike(f"%{team}%"))
    if name:
        stmt = stmt.where(PlayersStats.name.ilike(f"%{name}%"))
    stmt = stmt.order_by(
        PlayersStats.average_fanta_vote.desc().nulls_last()
    ).offset(skip).limit(limit)
    return db.scalars(stmt).all()


def get_player_history(db: Session, player_id: int) -> list[PlayersStats]:
    stmt = (
        select(PlayersStats)
        .where(PlayersStats.id == player_id)
        .order_by(PlayersStats.season.desc())
    )
    return db.scalars(stmt).all()


def get_seasons(db: Session) -> list[str]:
    stmt = select(distinct(PlayersStats.season)).order_by(PlayersStats.season.desc())
    return db.scalars(stmt).all()


def get_teams(db: Session, season: str | None = None) -> list[str]:
    stmt = select(distinct(PlayersStats.team)).order_by(PlayersStats.team)
    if season:
        stmt = stmt.where(PlayersStats.season == season)
    return db.scalars(stmt).all()


def get_rankings(
    db: Session,
    season: str,
    role: str | None = None,
    limit: int = 50,
) -> list[PlayersStats]:
    stmt = (
        select(PlayersStats)
        .where(PlayersStats.season == season)
        .where(PlayersStats.number_of_game_with_vote > 0)
    )
    if role:
        stmt = stmt.where(PlayersStats.role == role.upper())
    stmt = stmt.order_by(
        PlayersStats.average_fanta_vote.desc().nulls_last()
    ).limit(limit)
    return db.scalars(stmt).all()


def count_season_players(db: Session, season: str) -> int:
    stmt = select(func.count()).select_from(PlayersStats).where(PlayersStats.season == season)
    return db.scalar(stmt) or 0
