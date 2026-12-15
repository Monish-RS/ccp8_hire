import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List
from app.database import get_db
from app.models import User, Resume, Assessment, AssessmentResponse, Question, AptitudeQuestion, SkillProfile
from app.auth import get_current_user
from app.schemas import (
    AssessmentStartRequest, AssessmentSubmitResponseRequest, AssessmentResultsResponse
)
from app.core.difficulty_engine import update_ratings, DEFAULT_RATING
from app.core.answer_evaluator import evaluate_answer_hybrid
from app.core.dsa_engine import select_dsa_questions_for_resume

router = APIRouter(prefix="/assessment", tags=["Assessment Backend"])

@router.post("/start")
def start_full_assessment(
    req: AssessmentStartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assessment = Assessment(
        user_id=current_user.id,
        resume_id=req.resume_id,
        target_role=req.target_role or "Software Engineer",
        status="in_progress",
        section_scores={"community": 0.0, "aptitude": 0.0, "dsa": 0.0, "technical": 0.0}
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    # Fetch initial question set for each section
    db_questions = db.query(Question).all()
    seed_questions = [
        {"id": q.id, "topic": q.topic, "role": q.role, "question_text": q.question_text, "reference_answer": q.reference_answer, "difficulty_rating": q.difficulty_rating}
        for q in db_questions
    ]

    # Community questions
    comm_q = seed_questions[0] if seed_questions else {"id": 1, "question_text": "Sample web question"}
    
    # Aptitude question
    apt_q_db = db.query(AptitudeQuestion).first()
    apt_q = {
        "id": apt_q_db.id if apt_q_db else 1,
        "question_text": apt_q_db.question_text if apt_q_db else "Sample aptitude question",
        "options": apt_q_db.options if apt_q_db else ["A", "B", "C", "D"]
    }

    # DSA questions mapped to resume if provided
    candidate_skills = []
    if req.resume_id:
        resume = db.query(Resume).filter(Resume.id == req.resume_id).first()
        if resume and resume.parsed_data:
            candidate_skills = resume.parsed_data.get("skills", [])
    
    dsa_questions = select_dsa_questions_for_resume(candidate_skills, seed_questions, limit=2)
    tech_q = seed_questions[1] if len(seed_questions) > 1 else seed_questions[0]

    return {
        "assessment_id": assessment.id,
        "status": assessment.status,
        "sections": {
            "community": comm_q,
            "aptitude": apt_q,
            "dsa": dsa_questions,
            "technical": tech_q
        }
    }


@router.post("/{id}/submit-response")
def submit_assessment_response(
    id: int,
    req: AssessmentSubmitResponseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assessment = db.query(Assessment).filter(Assessment.id == id, Assessment.user_id == current_user.id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment session not found.")

    section = req.section_type.lower()
    score = 0.0
    is_correct = None
    eval_details = {}

    if section == "aptitude":
        apt_q = db.query(AptitudeQuestion).filter(AptitudeQuestion.id == req.question_id).first()
        if not apt_q:
            raise HTTPException(status_code=404, detail="Aptitude question not found.")
        
        is_correct = (req.selected_option == apt_q.correct_option)
        score = 1.0 if is_correct else 0.0
        eval_details = {
            "correct_option": apt_q.correct_option,
            "selected_option": req.selected_option,
            "explanation": apt_q.explanation
        }

    else:
        q_db = db.query(Question).filter(Question.id == req.question_id).first()
        ref_ans = q_db.reference_answer if q_db else "Sample reference answer"
        q_text = q_db.question_text if q_db else "Sample question"
        req_concepts = q_db.required_concepts if q_db else []

        eval_res = evaluate_answer_hybrid(q_text, ref_ans, req.user_answer, req_concepts)
        score = eval_res["final_score"]
        eval_details = eval_res

        # Elo rating update
        topic_name = q_db.topic if q_db else "Technical"
        sp = db.query(SkillProfile).filter(SkillProfile.user_id == current_user.id, SkillProfile.topic == topic_name).first()
        current_elo = sp.elo_rating if sp else DEFAULT_RATING
        elo_update = update_ratings(current_elo, q_db.difficulty_rating if q_db else 1200.0, score)
        
        if not sp:
            sp = SkillProfile(user_id=current_user.id, topic=topic_name, elo_rating=elo_update["candidate_rating_new"])
            db.add(sp)
        else:
            sp.elo_rating = elo_update["candidate_rating_new"]

    resp = AssessmentResponse(
        assessment_id=assessment.id,
        user_id=current_user.id,
        section_type=section,
        question_id=req.question_id,
        user_answer=req.user_answer,
        is_correct=is_correct,
        score=score,
        evaluation_details=eval_details
    )
    db.add(resp)

    # Recalculate section scores & overall assessment score
    responses = db.query(AssessmentResponse).filter(AssessmentResponse.assessment_id == assessment.id).all() + [resp]
    sec_map: Dict[str, List[float]] = {"community": [], "aptitude": [], "dsa": [], "technical": []}
    for r in responses:
        sec_map.setdefault(r.section_type, []).append(r.score)

    new_sec_scores = {sec: round(sum(scores)/max(len(scores), 1) * 100, 1) if scores else 0.0 for sec, scores in sec_map.items()}
    assessment.section_scores = new_sec_scores
    assessment.total_score = round(sum(new_sec_scores.values()) / max(len(new_sec_scores), 1), 1)

    if len(responses) >= 4:
        assessment.status = "completed"
        assessment.completed_at = datetime.datetime.utcnow()

    db.commit()

    return {
        "response_id": resp.id,
        "score": score,
        "is_correct": is_correct,
        "section_scores": new_sec_scores,
        "total_score": assessment.total_score,
        "assessment_status": assessment.status
    }


@router.get("/{id}/results", response_model=AssessmentResultsResponse)
def get_assessment_results(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assessment = db.query(Assessment).filter(Assessment.id == id, Assessment.user_id == current_user.id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    responses = db.query(AssessmentResponse).filter(AssessmentResponse.assessment_id == id).all()

    breakdown = [
        {
            "id": r.id,
            "section_type": r.section_type,
            "question_id": r.question_id,
            "user_answer": r.user_answer,
            "is_correct": r.is_correct,
            "score": r.score,
            "evaluation_details": r.evaluation_details,
            "answered_at": r.answered_at.isoformat()
        }
        for r in responses
    ]

    return AssessmentResultsResponse(
        assessment_id=assessment.id,
        user_id=assessment.user_id,
        status=assessment.status,
        total_score=assessment.total_score,
        section_scores=assessment.section_scores or {},
        responses_breakdown=breakdown
    )
