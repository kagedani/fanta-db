import json
import logging
from pathlib import Path

import polars as pl
import requests
import urllib3
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.models.players_stats import PlayersStats
from app.utils.conversion_utils import from_download_to_stats_dicts
from app.utils.request_utils import build_download_endpoint

logger = logging.getLogger(__name__)

_FILES_DIR = Path(__file__).parent.parent.parent / "files"

_TIMEOUT = (30, 30)


def _ensure_files_dir() -> None:
    _FILES_DIR.mkdir(parents=True, exist_ok=True)


def _make_session() -> requests.Session:
    urllib3.disable_warnings()
    s = requests.Session()
    s.verify = False
    return s


def _login(http: requests.Session) -> None:
    """Autentica su fantacalcio.it. Le cookie vengono gestite automaticamente dalla session."""
    endpoint = f"{settings.fantacalcio_endpoint}{settings.fantacalcio_login_path}"
    body = json.dumps({"username": settings.fanta_username, "password": settings.fanta_psw})
    headers = {"Content-Type": "application/json"}

    logger.info(f"Login to {endpoint}")
    response = http.post(endpoint, headers=headers, data=body, timeout=_TIMEOUT)
    if response.status_code not in (200, 201):
        raise RuntimeError(f"Login failed [{response.status_code}]: {response.reason}")
    logger.info("Login successful")


def _logout(http: requests.Session) -> None:
    endpoint = f"{settings.fantacalcio_endpoint}{settings.fantacalcio_logout_path}"
    try:
        http.post(endpoint, headers={"Content-Type": "application/json"}, data="", timeout=_TIMEOUT)
        logger.info("Logout successful")
    except Exception as exc:
        logger.warning(f"Logout failed (non-blocking): {exc}")


def _download_and_parse_season(http: requests.Session, season: str, season_code: str) -> list[dict]:
    """Scarica l'Excel di una stagione e lo converte in lista di dict."""
    _ensure_files_dir()
    download_endpoint = build_download_endpoint(
        settings.fantacalcio_endpoint,
        settings.fantacalcio_download_path,
        season_code,
    )
    logger.info(f"Downloading season {season} from {download_endpoint}")

    response = http.get(download_endpoint, timeout=_TIMEOUT)
    if response.status_code not in (200, 201):
        logger.error(f"Download failed [{response.status_code}]: {response.reason}")
        raise RuntimeError(f"Download failed [{response.status_code}]: {response.reason}")

    file_path = _FILES_DIR / f"season{season}.xlsx"
    file_path.write_bytes(response.content)
    logger.debug(f"Excel saved to {file_path}")

    df = pl.read_excel(
        source=str(file_path),
        sheet_id=1,
        xlsx2csv_options={"skip_empty_lines": True, "truncate_ragged_lines": True},
        read_csv_options={"has_header": True, "skip_rows": 1},
    )
    return from_download_to_stats_dicts(df.to_dicts(), season)


def _upsert_season(db: Session, season: str, records: list[dict]) -> int:
    """Elimina i dati esistenti della stagione e inserisce i nuovi (idempotente)."""
    db.execute(delete(PlayersStats).where(PlayersStats.season == season))
    db.bulk_insert_mappings(PlayersStats, records)
    db.commit()
    logger.info(f"Season {season}: {len(records)} records inserted")
    return len(records)


def import_season(season: str) -> int:
    """Importa una singola stagione. Gestisce login/logout autonomamente."""
    if season not in settings.fantacalcio_download_config:
        raise ValueError(f"Stagione '{season}' non configurata. Disponibili: {list(settings.fantacalcio_download_config.keys())}")

    season_code = settings.fantacalcio_download_config[season]
    http = _make_session()
    _login(http)
    try:
        records = _download_and_parse_season(http, season, season_code)
        with SessionLocal() as db:
            return _upsert_season(db, season, records)
    finally:
        _logout(http)


def import_all_seasons() -> dict[str, int]:
    """Importa tutte le stagioni configurate. Login singolo, logout al termine."""
    http = _make_session()
    _login(http)
    results: dict[str, int] = {}
    try:
        for season, season_code in settings.fantacalcio_download_config.items():
            try:
                records = _download_and_parse_season(http, season, season_code)
                with SessionLocal() as db:
                    results[season] = _upsert_season(db, season, records)
            except Exception as exc:
                logger.error(f"Error importing season {season}: {exc}")
                results[season] = -1
    finally:
        _logout(http)
    return results
