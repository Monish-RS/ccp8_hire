import pytest
from app.core.difficulty_engine import update_ratings, calculate_expected_score, select_next_question

def test_elo_rating_increases_on_high_score():
    s_initial = 1200.0
    d_initial = 1200.0
    actual = 1.0  # Perfect score

    res = update_ratings(s_initial, d_initial, actual)
    assert res["candidate_rating_new"] > s_initial
    assert res["question_difficulty_new"] < d_initial
    assert res["rating_change"] > 0

def test_elo_rating_decreases_on_low_score():
    s_initial = 1200.0
    d_initial = 1200.0
    actual = 0.0  # Zero score

    res = update_ratings(s_initial, d_initial, actual)
    assert res["candidate_rating_new"] < s_initial
    assert res["question_difficulty_new"] > d_initial
    assert res["rating_change"] < 0

def test_select_next_question_weakest_topic():
    candidate_ratings = {"Python": 1400.0, "SQL": 1000.0}
    questions = [
        {"id": 1, "topic": "Python", "difficulty_rating": 1400.0},
        {"id": 2, "topic": "SQL", "difficulty_rating": 1050.0},
        {"id": 3, "topic": "SQL", "difficulty_rating": 1500.0}
    ]
    asked = []

    selected = select_next_question(candidate_ratings, questions, asked)
    assert selected["topic"] == "SQL"
    assert selected["id"] == 2  # Closest to 1000.0 rating
