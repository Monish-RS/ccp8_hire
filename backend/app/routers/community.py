import json
import os
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.database import get_db
from app.models import Question, Resume
from app.schemas import CommunitySchema, QuestionResponse
from app.core.question_generator import generate_rag_question
from app.core.external_problem_fetcher import get_external_questions_for_skills, fetch_leetcode_questions, fetch_gfg_questions

router = APIRouter(prefix="/questions", tags=["Community Questions"])

COMMUNITIES_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "communities.json")

def load_communities() -> List[Dict[str, Any]]:
    if os.path.exists(COMMUNITIES_PATH):
        with open(COMMUNITIES_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

@router.get("/communities", response_model=List[CommunitySchema])
def list_communities():
    return load_communities()

@router.get("/community/{community_id}", response_model=List[QuestionResponse])
def get_community_questions(
    community_id: str,
    difficulty: Optional[float] = Query(None, description="Target difficulty rating (e.g. 1200.0)"),
    resume_id: Optional[int] = Query(None, description="Optional Candidate Resume ID for custom question generation"),
    limit: int = Query(6, ge=1, le=10),
    db: Session = Depends(get_db)
):
    communities = load_communities()
    matched_comm = next((c for c in communities if c["id"] == community_id), None)
    
    if not matched_comm:
        raise HTTPException(status_code=404, detail=f"Community '{community_id}' not found.")

    topics = matched_comm["associated_topics"]
    db_questions = db.query(Question).all()

    # Retrieve candidate resume if resume_id is passed
    resume_data = None
    if resume_id:
        resume = db.query(Resume).filter(Resume.id == resume_id).first()
        if resume and resume.parsed_data:
            resume_data = resume.parsed_data

    # Filter seed bank by community associated topics
    matching_q = [
        q for q in db_questions
        if q.topic in topics or any(t.lower() in q.topic.lower() for t in topics)
    ]

    if difficulty:
        matching_q.sort(key=lambda q: abs(q.difficulty_rating - difficulty))

    result = []
    for q in matching_q:
        result.append(QuestionResponse(
            id=q.id,
            topic=q.topic,
            role=q.role,
            question_text=q.question_text,
            difficulty_rating=q.difficulty_rating
        ))

    # Fetch live LeetCode & GeeksforGeeks API questions for community topics / candidate skills
    candidate_skills = resume_data.get("skills", []) if resume_data else topics
    external_qs = get_external_questions_for_skills(candidate_skills, limit=3)

    for idx, eq in enumerate(external_qs):
        result.append(QuestionResponse(
            id=800 + idx,
            topic=eq["topic"],
            role=eq.get("role", "Software Engineer"),
            question_text=eq["question_text"],
            difficulty_rating=eq.get("difficulty_rating", 1250.0)
        ))

    # Generate personalized Gemini AI question if resume_id provided or if result set is under limit
    if (resume_data or len(result) < limit) and db_questions:
        target_diff = difficulty or 1200.0
        seed_data = [
            {"id": q.id, "topic": q.topic, "role": q.role, "question_text": q.question_text, "reference_answer": q.reference_answer, "difficulty_rating": q.difficulty_rating}
            for q in db_questions
        ]
        topic_to_use = topics[0] if topics else "Software Engineering"
        rag_q = generate_rag_question(topic_to_use, target_diff, seed_data, resume_data=resume_data)
        
        result.insert(0, QuestionResponse(
            id=999,
            topic=rag_q["topic"],
            role=rag_q.get("role", "Software Engineer"),
            question_text=rag_q["question_text"],
            difficulty_rating=rag_q.get("difficulty_rating", target_diff)
        ))

    return result[:limit]
