import pytest
from app.core.question_generator import generate_rag_question, retrieve_similar_questions

def test_generate_rag_question_returns_valid_structure():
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

    q = generate_rag_question("Python", 1200.0, seed_questions, "Backend Engineer")
    assert "question_text" in q
    assert "reference_answer" in q
    assert "difficulty_rating" in q
