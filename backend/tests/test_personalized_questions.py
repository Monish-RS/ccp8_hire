import pytest
from app.core.question_generator import generate_rag_question

def test_personalized_question_references_resume_content():
    seed_questions = [
        {
            "id": 1,
            "topic": "Python",
            "role": "Backend Engineer",
            "question_text": "What is Python GIL?",
            "reference_answer": "Global Interpreter Lock in CPython.",
            "difficulty_rating": 1200.0,
            "required_concepts": ["GIL", "CPython"]
        }
    ]

    resume_data = {
        "name": "Alex Mercer",
        "skills": ["FastAPI", "PostgreSQL", "Docker"],
        "projects": [
            {
                "name": "HireSense Engine",
                "description": "AI-powered interview Preparation Platform",
                "technologies": ["FastAPI", "Python"]
            }
        ]
    }

    q = generate_rag_question(
        topic="FastAPI",
        target_difficulty=1200.0,
        seed_questions=seed_questions,
        role="Backend Engineer",
        resume_data=resume_data
    )

    assert "question_text" in q
    # Verify that the generated question explicitly references something specific from the resume (project name or skill)
    q_text = q["question_text"]
    assert "HireSense Engine" in q_text or "FastAPI" in q_text
