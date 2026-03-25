from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PlayerStatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    season: str
    role: str
    mantra_role: str | None = None
    name: str
    team: str
    number_of_game_with_vote: int = 0
    average_vote: float | None = None
    average_fanta_vote: float | None = None
    goal_made: int | None = None
    goal_taken: int | None = None
    penalty_saved: int | None = None
    penalty_kicked: int | None = None
    penalty_made: int | None = None
    penalty_missed: int | None = None
    assist: int | None = None
    yellow_card: int | None = None
    red_card: int | None = None
    autogol: int | None = None
    insert_datetime: datetime | None = None


class PlayerSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    team: str
    role: str
    mantra_role: str | None = None
    season: str
    number_of_game_with_vote: int = 0
    average_vote: float | None = None
    average_fanta_vote: float | None = None


class PlayerHistoryResponse(BaseModel):
    """Storico di un singolo giocatore su tutte le stagioni disponibili."""

    id: int
    name: str
    seasons: list[PlayerStatsResponse]
