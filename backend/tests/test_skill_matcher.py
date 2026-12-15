import pytest
from app.core.skill_matcher import calculate_match_score

def test_skill_matcher_exact_match():
    candidate_skills = ["Python", "FastAPI", "PostgreSQL", "Docker"]
    jd = "Looking for a Backend Developer skilled in Python, FastAPI, PostgreSQL, and Docker."

    res = calculate_match_score(candidate_skills, jd)
    assert res["match_score"] >= 70.0
    assert "Python" in res["matched_skills"]
    assert res["fallback_used"] in ["sentence-transformers", "tfidf"]

def test_skill_matcher_partial_and_missing_skills():
    candidate_skills = ["Flask", "MySQL", "JavaScript"]
    jd = "Seeking Backend Engineer proficient in Python, FastAPI, PostgreSQL, and Docker."

    res = calculate_match_score(candidate_skills, jd)
    assert isinstance(res["match_score"], float)
    assert len(res["missing_skills"]) > 0 or len(res["partial_matches"]) > 0
