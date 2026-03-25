import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.config import settings
from app.schemas.season import ImportStatusResponse
from app.services import import_service

router = APIRouter(prefix="/import", tags=["import"])
logger = logging.getLogger(__name__)


@router.post("/season/{season}", response_model=ImportStatusResponse, status_code=status.HTTP_202_ACCEPTED)
def trigger_season_import(season: str, background_tasks: BackgroundTasks):
    """
    Avvia l'import di una singola stagione in background.
    Stagioni disponibili: 2021, 2122, 2223, 2324, 2425.
    """
    if season not in settings.fantacalcio_download_config:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Stagione '{season}' non valida. Disponibili: {list(settings.fantacalcio_download_config.keys())}",
        )
    logger.info(f"Season import triggered via API: {season}")
    background_tasks.add_task(import_service.import_season, season)
    return ImportStatusResponse(
        season=season,
        status="started",
        message=f"Import della stagione {season} avviato in background.",
    )
