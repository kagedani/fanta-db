from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.player import PlayerSummaryResponse
from app.schemas.season import FormationResponse, SeasonResponse
from app.services import formation_service, player_service
from app.services.formation_service import get_supported_modules

router = APIRouter(prefix="/seasons", tags=["seasons"])


@router.get("", response_model=list[SeasonResponse])
def list_seasons(db: Session = Depends(get_db)):
    """Lista delle stagioni disponibili con conteggio giocatori."""
    seasons = player_service.get_seasons(db)
    return [
        SeasonResponse(season=s, total_players=player_service.count_season_players(db, s))
        for s in seasons
    ]


@router.get("/{season}/rankings", response_model=list[PlayerSummaryResponse])
def get_rankings(
    season: str,
    role: str | None = Query(None, description="Filtro ruolo: P, D, C, A"),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Classifica giocatori per stagione, ordinata per media fantavoto."""
    players = player_service.get_rankings(db, season=season, role=role, limit=limit)
    if not players:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Nessun dato per la stagione {season}.")
    return players


@router.get("/{season}/teams", response_model=list[str])
def get_teams(season: str, db: Session = Depends(get_db)):
    """Lista squadre presenti in una stagione."""
    teams = player_service.get_teams(db, season=season)
    if not teams:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Nessuna squadra per la stagione {season}.")
    return teams


@router.get("/{season}/formations", response_model=FormationResponse)
def get_ideal_formation(
    season: str,
    module: str = Query("4-4-2", description=f"Modulo tattico. Disponibili: {get_supported_modules()}"),
    db: Session = Depends(get_db),
):
    """Formazione ideale per una stagione e un modulo tattico."""
    return formation_service.get_ideal_formation(db, season=season, module=module)
