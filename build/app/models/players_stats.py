from datetime import datetime

from sqlalchemy import String, Integer, Float, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PlayersStats(Base):
    __tablename__ = "PLAYERS_STATS"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    season: Mapped[str] = mapped_column(String(4), primary_key=True)
    role: Mapped[str] = mapped_column(String(1), primary_key=True)
    name: Mapped[str] = mapped_column(String(50), primary_key=True)
    team: Mapped[str] = mapped_column(String(25), primary_key=True)
    mantra_role: Mapped[str | None] = mapped_column(String(10))
    number_of_game_with_vote: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    average_vote: Mapped[float | None] = mapped_column(Float)
    average_fanta_vote: Mapped[float | None] = mapped_column(Float)
    goal_made: Mapped[int | None] = mapped_column(Integer)
    goal_taken: Mapped[int | None] = mapped_column(Integer)
    penalty_saved: Mapped[int | None] = mapped_column(Integer)
    penalty_kicked: Mapped[int | None] = mapped_column(Integer)
    penalty_made: Mapped[int | None] = mapped_column(Integer)
    penalty_missed: Mapped[int | None] = mapped_column(Integer)
    assist: Mapped[int | None] = mapped_column(Integer)
    yellow_card: Mapped[int | None] = mapped_column(Integer)
    red_card: Mapped[int | None] = mapped_column(Integer)
    autogol: Mapped[int | None] = mapped_column(Integer)
    insert_datetime: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now(),
    )
