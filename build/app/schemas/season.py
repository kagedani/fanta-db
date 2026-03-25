from pydantic import BaseModel, ConfigDict, Field


class SeasonResponse(BaseModel):
    season: str = Field(..., description="Codice stagione, es. '2425'")
    total_players: int


class FormationPlayerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    team: str
    role: str
    mantra_role: str | None = None
    number_of_game_with_vote: int = 0
    average_vote: float | None = None
    average_fanta_vote: float | None = None
    weighted_score: float = Field(..., description="Punteggio pesato: media_fanta * partite_giocate / 38")


class FormationResponse(BaseModel):
    season: str
    module: str
    players_by_role: dict[str, list[FormationPlayerResponse]]


class ImportStatusResponse(BaseModel):
    season: str
    status: str
    message: str
