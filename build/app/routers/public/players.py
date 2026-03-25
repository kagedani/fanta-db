from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_db
from app.schemas.player import PlayerHistoryResponse, PlayerStatsResponse, PlayerSummaryResponse
from app.services import player_service

router = APIRouter(prefix="/players", tags=["players"])


@router.get("", response_model=list[PlayerSummaryResponse])
def list_players(
    season: str | None = Query(None, description="Filtro stagione, es. '2425'"),
    role: str | None = Query(None, description="Filtro ruolo: P, D, C, A"),
    team: str | None = Query(None, description="Filtro squadra (parziale)"),
    name: str | None = Query(None, description="Filtro nome (parziale)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Lista giocatori con filtri opzionali per stagione, ruolo, squadra e nome."""
    return player_service.get_players(db, season=season, role=role, team=team, name=name, skip=skip, limit=limit)


@router.get("/{player_id}", response_model=PlayerHistoryResponse)
def get_player_history(player_id: int, db: Session = Depends(get_db)):
    """Storico completo di un giocatore su tutte le stagioni disponibili."""
    seasons = player_service.get_player_history(db, player_id)
    if not seasons:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Giocatore {player_id} non trovato.")
    return PlayerHistoryResponse(
        id=player_id,
        name=seasons[0].name,
        seasons=[PlayerStatsResponse.model_validate(s) for s in seasons],
    )
