import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, SkillProfile, InterviewSession, Answer
from app.auth import get_current_user
from app.schemas import DashboardAnalyticsResponse, TopicSkillProfile, ReviewQueueItem

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/dashboard/{user_id}", response_model=DashboardAnalyticsResponse)
def get_dashboard_analytics(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to view these analytics.")

    sessions = db.query(InterviewSession).filter(InterviewSession.user_id == user_id).all()
    answers = db.query(Answer).filter(Answer.user_id == user_id).all()
    skill_profiles = db.query(SkillProfile).filter(SkillProfile.user_id == user_id).all()

    avg_score = round(sum(a.final_score for a in answers) / max(len(answers), 1), 3) if answers else 0.0

    topic_ratings = [
        TopicSkillProfile(
            topic=sp.topic,
            elo_rating=sp.elo_rating,
            interval=sp.interval,
            repetitions=sp.repetitions,
            next_review_at=sp.next_review_at
        )
        for sp in skill_profiles
    ]

    score_history = [
        {
            "session_id": s.id,
            "target_role": s.target_role,
            "total_score": s.total_score,
            "started_at": s.started_at.isoformat()
        }
        for s in sessions
    ]

    weakest = sorted(skill_profiles, key=lambda sp: sp.elo_rating)[:3]
    weakest_topics = [sp.topic for sp in weakest] if weakest else ["Python", "System Design"]

    return DashboardAnalyticsResponse(
        user_id=user_id,
        total_sessions=len(sessions),
        total_answers=len(answers),
        overall_average_score=avg_score,
        topic_ratings=topic_ratings,
        score_history=score_history,
        weakest_topics=weakest_topics
    )


@router.get("/review-queue/{user_id}", response_model=list[ReviewQueueItem])
def get_review_queue(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized.")

    now = datetime.datetime.utcnow()
    profiles = db.query(SkillProfile).filter(SkillProfile.user_id == user_id).all()
    
    queue = []
    for sp in profiles:
        due_status = "upcoming"
        if sp.next_review_at.date() < now.date():
            due_status = "overdue"
        elif sp.next_review_at.date() == now.date():
            due_status = "due_today"

        queue.append(ReviewQueueItem(
            topic=sp.topic,
            elo_rating=sp.elo_rating,
            interval=sp.interval,
            repetitions=sp.repetitions,
            due_status=due_status,
            next_review_at=sp.next_review_at
        ))

    # Order by due status (overdue first, then due today)
    order_map = {"overdue": 0, "due_today": 1, "upcoming": 2}
    queue.sort(key=lambda item: (order_map[item.due_status], item.next_review_at))

    return queue
