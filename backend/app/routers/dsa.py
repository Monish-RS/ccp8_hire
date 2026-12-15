from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models import User, Resume, Question, SkillProfile
from app.auth import get_current_user
from app.schemas import DSAQuestionResponse
from app.core.dsa_engine import select_dsa_questions_for_resume
from app.core.external_problem_fetcher import get_external_questions_for_skills

router = APIRouter(prefix="/dsa", tags=["DSA Prep"])

@router.get("/questions/for-resume/{resume_id}", response_model=List[DSAQuestionResponse])
def get_dsa_questions_for_resume_id(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    skills = resume.parsed_data.get("skills", []) if resume.parsed_data else []

    db_questions = db.query(Question).all()
    seed_data = [
        {
            "id": q.id,
            "topic": q.topic,
            "role": q.role,
            "question_text": q.question_text,
            "reference_answer": q.reference_answer,
            "difficulty_rating": q.difficulty_rating,
        }
        for q in db_questions
    ]

    # Fetch live questions from LeetCode & GeeksforGeeks APIs for candidate skills
    external_questions = get_external_questions_for_skills(skills, limit=3)
    for eq in external_questions:
        seed_data.append({
            "id": eq["id"],
            "topic": eq["topic"],
            "role": eq.get("role", "Software Engineer"),
            "question_text": eq["question_text"],
            "reference_answer": eq.get("reference_answer", ""),
            "difficulty_rating": eq.get("difficulty_rating", 1250.0),
        })

    selected_questions = select_dsa_questions_for_resume(skills, seed_data, limit=4)

    return [
        DSAQuestionResponse(
            id=q["id"],
            topic=q["topic"],
            linked_skill=q.get("linked_skill", "General DSA"),
            question_text=q["question_text"],
            difficulty_rating=q.get("difficulty_rating", 1200.0)
        )
        for q in selected_questions
    ]
