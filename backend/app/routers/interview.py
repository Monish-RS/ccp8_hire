import os
import json
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User, InterviewSession, Question, Answer, SkillProfile, Resume
from app.auth import get_current_user
from app.schemas import (
    SessionCreateRequest, SessionResponse, QuestionResponse, AnswerSubmitRequest,
    AnswerEvaluationResponse, EvaluationFeedback, RubricBreakdown, CommunicationMetrics
)
from app.core.difficulty_engine import select_next_question, update_ratings, DEFAULT_RATING
from app.core.question_generator import generate_rag_question
from app.core.answer_evaluator import evaluate_answer_hybrid
from app.core.spaced_repetition import calculate_sm2_schedule
from app.core.speech_analyzer import analyze_speech_whisper_or_fallback

router = APIRouter(prefix="/interview", tags=["Interview"])

@router.post("/session/start")
def start_interview_session(
    req: SessionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = InterviewSession(
        user_id=current_user.id,
        resume_id=req.resume_id,
        target_role=req.target_role,
        status="active"
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return {"session_id": session.id, "target_role": session.target_role, "status": session.status}


@router.get("/session/{id}/next-question", response_model=QuestionResponse)
def get_next_question(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(InterviewSession).filter(
        InterviewSession.id == id, InterviewSession.user_id == current_user.id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    # Fetch candidate topic ratings from SkillProfile
    profiles = db.query(SkillProfile).filter(SkillProfile.user_id == current_user.id).all()
    topic_ratings = {p.topic: p.elo_rating for p in profiles}

    
    # Get previously asked question IDs in this session
    previous_answers = db.query(Answer).filter(Answer.session_id == id).all()
    asked_ids = [a.question_id for a in previous_answers]

    # Fetch all questions from DB bank
    db_questions = db.query(Question).all()
    seed_data = [
        {
            "id": q.id,
            "topic": q.topic,
            "role": q.role,
            "question_text": q.question_text,
            "reference_answer": q.reference_answer,
            "difficulty_rating": q.difficulty_rating,
            "required_concepts": q.required_concepts or []
        }
        for q in db_questions
    ]

    if not seed_data:
        raise HTTPException(status_code=500, detail="Question bank is empty. Seed questions first.")

    # Fetch candidate resume data if session has a resume attached
    resume_data = None
    if session.resume_id:
        resume = db.query(Resume).filter(Resume.id == session.resume_id).first()
        if resume and resume.parsed_data:
            resume_data = resume.parsed_data

    # Algorithm 3: Select next question targeting weakest topic & matching difficulty
    selected = select_next_question(topic_ratings, seed_data, asked_ids)

    if not selected:
        # Generate new question via Algorithm 6 (RAG) with Gemini / LeetCode / GFG context
        weakest_topic = min(topic_ratings.keys(), key=lambda t: topic_ratings[t]) if topic_ratings else "Python"
        target_diff = topic_ratings.get(weakest_topic, DEFAULT_RATING)
        
        new_q_dict = generate_rag_question(weakest_topic, target_diff, seed_data, session.target_role, resume_data=resume_data)
        
        # Persist generated question to DB
        new_q_db = Question(
            topic=new_q_dict["topic"],
            role=new_q_dict.get("role", session.target_role),
            question_text=new_q_dict["question_text"],
            reference_answer=new_q_dict["reference_answer"],
            difficulty_rating=new_q_dict.get("difficulty_rating", target_diff),
            required_concepts=new_q_dict.get("required_concepts", [])
        )
        db.add(new_q_db)
        db.commit()
        db.refresh(new_q_db)
        
        return QuestionResponse(
            id=new_q_db.id,
            topic=new_q_db.topic,
            role=new_q_db.role,
            question_text=new_q_db.question_text,
            difficulty_rating=new_q_db.difficulty_rating
        )

    # Personalize question if candidate resume projects/skills exist
    q_text = selected["question_text"]
    if resume_data:
        projects = resume_data.get("projects", [])
        proj_name = projects[0].get("name", "your portfolio project") if projects and isinstance(projects[0], dict) else "your project"
        skills = resume_data.get("skills", [])
        if selected["topic"] in skills or any(s.lower() in selected["topic"].lower() for s in skills):
            q_text = f"In your project '{proj_name}', how did you apply {selected['topic']}? {selected['question_text']}"

    return QuestionResponse(
        id=selected["id"],
        topic=selected["topic"],
        role=selected.get("role"),
        question_text=q_text,
        difficulty_rating=selected["difficulty_rating"]
    )


@router.post("/answer", response_model=AnswerEvaluationResponse)
async def submit_answer(
    session_id: int = Form(...),
    question_id: int = Form(...),
    answer_text: str = Form(...),
    audio_file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    question = db.query(Question).filter(Question.id == question_id).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found.")

    # Optional Algorithm 7 Speech Analysis if audio provided
    comm_metrics = None
    if audio_file:
        audio_bytes = await audio_file.read()
        comm_metrics_dict = analyze_speech_whisper_or_fallback(audio_bytes=audio_bytes, text_transcript=answer_text)
        comm_metrics = CommunicationMetrics(
            filler_word_rate=comm_metrics_dict["filler_word_rate"],
            speaking_pace_wpm=comm_metrics_dict["speaking_pace_wpm"],
            long_pauses_count=comm_metrics_dict["long_pauses_count"],
            detected_fillers=comm_metrics_dict["detected_fillers"]
        )

    # Algorithm 4: Hybrid Answer Evaluation
    eval_result = evaluate_answer_hybrid(
        question_text=question.question_text,
        reference_answer=question.reference_answer,
        candidate_answer=answer_text,
        required_concepts=question.required_concepts or []
    )

    final_score = eval_result["final_score"]

    # Algorithm 3: Elo Rating Update for Topic & Question Difficulty
    sp = db.query(SkillProfile).filter(
        SkillProfile.user_id == current_user.id,
        SkillProfile.topic == question.topic
    ).first()

    current_elo = sp.elo_rating if sp else DEFAULT_RATING
    elo_update = update_ratings(
        candidate_rating=current_elo,
        question_difficulty=question.difficulty_rating,
        actual_score=final_score
    )

    if not sp:
        sp = SkillProfile(
            user_id=current_user.id,
            topic=question.topic,
            elo_rating=elo_update["candidate_rating_new"]
        )
        db.add(sp)
    else:
        sp.elo_rating = elo_update["candidate_rating_new"]

    question.difficulty_rating = elo_update["question_difficulty_new"]

    # Algorithm 5: Spaced Repetition SM-2 Update
    sm2_res = calculate_sm2_schedule(
        evaluation_score=final_score,
        current_ease_factor=sp.ease_factor,
        current_interval=sp.interval,
        current_repetitions=sp.repetitions
    )

    sp.ease_factor = sm2_res["ease_factor"]
    sp.interval = sm2_res["interval"]
    sp.repetitions = sm2_res["repetitions"]
    sp.next_review_at = sm2_res["next_review_at"]

    # Persist Answer Record
    answer_rec = Answer(
        session_id=session.id,
        user_id=current_user.id,
        question_id=question.id,
        answer_text=answer_text,
        final_score=final_score,
        semantic_score=eval_result["semantic_score"],
        keyword_score=eval_result["keyword_score"],
        rubric_score=eval_result["rubric_score"],
        feedback=eval_result["feedback"],
        communication_metrics=comm_metrics.dict() if comm_metrics else None
    )
    db.add(answer_rec)

    # Update session average score
    all_answers = db.query(Answer).filter(Answer.session_id == session.id).all() + [answer_rec]
    session.total_score = round(sum(a.final_score for a in all_answers) / len(all_answers), 3)

    db.commit()
    db.refresh(answer_rec)

    return AnswerEvaluationResponse(
        answer_id=answer_rec.id,
        final_score=final_score,
        semantic_score=eval_result["semantic_score"],
        keyword_score=eval_result["keyword_score"],
        rubric_score=eval_result["rubric_score"],
        feedback=EvaluationFeedback(
            strengths=eval_result["feedback"]["strengths"],
            gaps=eval_result["feedback"]["gaps"],
            suggested_next_step=eval_result["feedback"]["suggested_next_step"],
            rubric_breakdown=RubricBreakdown(**eval_result["feedback"]["rubric_breakdown"]),
            concepts_identified=eval_result["feedback"]["concepts_identified"],
            missing_concepts=eval_result["feedback"]["missing_concepts"]
        ),
        communication_metrics=comm_metrics,
        updated_topic_elo=elo_update["candidate_rating_new"],
        next_review_days=sm2_res["interval"]
    )
