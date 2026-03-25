import logging

from fastapi import APIRouter, BackgroundTasks, Depends, status

from app.dependencies import require_api_key
from app.schemas.season import ImportStatusResponse
from app.services import import_service

router = APIRouter(prefix="/import", tags=["import (admin)"])
logger = logging.getLogger(__name__)


@router.post(
    "/all",
    response_model=ImportStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_api_key)],
)
def trigger_full_import(background_tasks: BackgroundTasks):
    """
    [PRIVATO — richiede X-API-Key]
    Avvia l'import di tutte le stagioni configurate in background.
    """
    logger.info("Full import triggered via private API")
    background_tasks.add_task(import_service.import_all_seasons)
    return ImportStatusResponse(
        season="all",
        status="started",
        message="Import di tutte le stagioni avviato in background.",
    )
