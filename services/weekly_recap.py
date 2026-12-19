"""Bounded aggregate of one profile's persisted activity in the current week."""

from datetime import date, timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from database.models import (
    Category, Discovery, LearningHistory, QuizAttempt, Source, SpacedReview, User, UserDiscovery,
)


def weekly_recap(session: Session, user: User, through: date) -> dict:
    start = through - timedelta(days=through.weekday())
    views = (
        LearningHistory.user_id == user.id,
        LearningHistory.date.between(start, through),
        LearningHistory.interaction_type == "viewed",
    )
    viewed, days = session.execute(
        select(
            func.count(distinct(LearningHistory.discovery_id)),
            func.count(distinct(LearningHistory.date)),
        ).where(*views)
    ).one()
    favorites = session.execute(
        select(Category.name, func.count(distinct(Discovery.id)))
        .select_from(LearningHistory)
        .join(Discovery, LearningHistory.discovery_id == Discovery.id)
        .join(Category, Discovery.category_id == Category.id)
        .join(UserDiscovery, UserDiscovery.discovery_id == Discovery.id)
        .where(*views, UserDiscovery.user_id == user.id, UserDiscovery.favorite.is_(True))
        .group_by(Category.name)
        .order_by(func.count(distinct(Discovery.id)).desc(), Category.name)
        .limit(10)
    ).all()
    attempts, answered, correct = session.execute(
        select(
            func.count(QuizAttempt.id),
            func.coalesce(func.sum(QuizAttempt.total_questions), 0),
            func.coalesce(func.sum(QuizAttempt.score), 0),
        ).where(QuizAttempt.user_id == user.id, QuizAttempt.date.between(start, through))
    ).one()
    due = session.scalar(
        select(func.count(SpacedReview.id)).where(
            SpacedReview.user_id == user.id, SpacedReview.next_review_date <= through
        )
    )
    recent = session.execute(
        select(Discovery.id, Discovery.title, Source.url)
        .select_from(LearningHistory)
        .join(Discovery, LearningHistory.discovery_id == Discovery.id)
        .outerjoin(Source, Discovery.source_id == Source.id)
        .where(*views)
        .group_by(Discovery.id, Discovery.title, Source.url)
        .order_by(func.max(LearningHistory.date).desc(), Discovery.id.desc())
        .limit(5)
    )
    return {
        "week_start": start,
        "through": through,
        "discoveries_viewed": viewed,
        "active_days": days,
        "favorite_topics": dict(favorites),
        "quiz_attempts": attempts,
        "questions_answered": answered,
        "correct_answers": correct,
        "reviews_due": due or 0,
        "recent_discoveries": [
            {"discovery_id": identity, "title": title, "source_url": url}
            for identity, title, url in recent
        ],
    }
