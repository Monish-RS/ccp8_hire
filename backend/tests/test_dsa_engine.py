import pytest
from app.core.dsa_engine import get_dsa_topics_for_skills, select_dsa_questions_for_resume

def test_dsa_topics_mapping():
    python_topics = get_dsa_topics_for_skills(["Python", "FastAPI"])
    sql_topics = get_dsa_topics_for_skills(["SQL", "Machine Learning"])

    assert len(python_topics) > 0
    assert len(sql_topics) > 0
    assert python_topics != sql_topics

def test_select_dsa_questions_distinct_for_resumes():
    questions_bank = [
        {"id": 1, "topic": "Data Structures", "question_text": "Implement array reversal", "difficulty_rating": 1100.0},
        {"id": 2, "topic": "SQL", "question_text": "Explain B-Tree indexing in PostgreSQL", "difficulty_rating": 1200.0},
        {"id": 3, "topic": "Python", "question_text": "Explain recursion time complexity", "difficulty_rating": 1150.0},
        {"id": 4, "topic": "Data Structures", "question_text": "Compare Hash Tables and Red-Black Trees", "difficulty_rating": 1250.0}
    ]

    resume_a_skills = ["Python", "FastAPI"]
    resume_b_skills = ["SQL", "Machine Learning"]

    res_a = select_dsa_questions_for_resume(resume_a_skills, questions_bank, limit=2)
    res_b = select_dsa_questions_for_resume(resume_b_skills, questions_bank, limit=2)

    assert len(res_a) == 2
    assert len(res_b) == 2
    # Verify question selection is traceable to skills
    assert res_a[0]["linked_skill"] in resume_a_skills
    assert res_b[0]["linked_skill"] in resume_b_skills
