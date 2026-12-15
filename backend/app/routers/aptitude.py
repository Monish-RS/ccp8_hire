from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database import get_db
from app.models import User, AptitudeQuestion, SkillProfile
from app.auth import get_current_user
from app.schemas import AptitudeQuestionResponse, AptitudeSubmitRequest, AptitudeSubmitResponse
from app.core.difficulty_engine import update_ratings, DEFAULT_RATING

router = APIRouter(prefix="/aptitude", tags=["Aptitude Engine"])

@router.get("/questions", response_model=List[AptitudeQuestionResponse])
def get_aptitude_questions(
    category: Optional[str] = Query(None, description="Category: quantitative, logical, verbal"),
    difficulty: Optional[str] = Query(None, description="Difficulty: easy, medium, hard"),
    count: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db)
):
    query = db.query(AptitudeQuestion)
    if category:
        query = query.filter(AptitudeQuestion.category == category.lower())
    if difficulty:
        query = query.filter(AptitudeQuestion.difficulty == difficulty.lower())

    questions = query.limit(count).all()
    if not questions:
        questions = db.query(AptitudeQuestion).limit(count).all()

    return [
        AptitudeQuestionResponse(
            id=q.id,
            category=q.category,
            difficulty=q.difficulty,
            question_text=q.question_text,
            options=q.options
        )
        for q in questions
    ]


@router.post("/submit", response_model=AptitudeSubmitResponse)
def submit_aptitude_answer(
    req: AptitudeSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    question = db.query(AptitudeQuestion).filter(AptitudeQuestion.id == req.question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Aptitude question not found.")

    is_correct = (req.selected_option == question.correct_option)
    actual_score = 1.0 if is_correct else 0.0

    # Algorithm 3: Elo Rating update for candidate in aptitude category
    topic_name = f"Aptitude: {question.category}"
    sp = db.query(SkillProfile).filter(
        SkillProfile.user_id == current_user.id,
        SkillProfile.topic == topic_name
    ).first()

    current_elo = sp.elo_rating if sp else DEFAULT_RATING
    # Map difficulty level to Elo numerical difficulty
    diff_elo_map = {"easy": 1050.0, "medium": 1200.0, "hard": 1400.0}
    q_elo = diff_elo_map.get(question.difficulty.lower(), 1200.0)

    elo_update = update_ratings(
        candidate_rating=current_elo,
        question_difficulty=q_elo,
        actual_score=actual_score
    )

    if not sp:
        sp = SkillProfile(
            user_id=current_user.id,
            topic=topic_name,
            elo_rating=elo_update["candidate_rating_new"]
        )
        db.add(sp)
    else:
        sp.elo_rating = elo_update["candidate_rating_new"]

    db.commit()

    return AptitudeSubmitResponse(
        correct=is_correct,
        correct_option=question.correct_option,
        explanation=question.explanation or "No explanation provided.",
        category_elo=elo_update["candidate_rating_new"],
        rating_change=elo_update["rating_change"]
    )
