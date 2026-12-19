from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class StatisticsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_discoveries: int = 0
    total_favorites: int = 0
    current_streak: int = 0
    longest_streak: int = 0
    xp: int = 0
    level: int = 0
    quiz_attempts: int = 0
    average_quiz_score: float = 0.0
    category_breakdown: dict[str, int] = {}
    monthly_activity: dict[str, int] = {}


class RecapDiscovery(BaseModel):
    discovery_id: int
    title: str
    source_url: str | None


class WeeklyRecapResponse(BaseModel):
    week_start: date
    through: date
    discoveries_viewed: int
    active_days: int
    favorite_topics: dict[str, int] = Field(default_factory=dict)
    quiz_attempts: int
    questions_answered: int
    correct_answers: int
    reviews_due: int
    recent_discoveries: list[RecapDiscovery] = Field(default_factory=list)
