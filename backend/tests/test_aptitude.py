import pytest
from app.models import AptitudeQuestion
from app.routers.aptitude import submit_aptitude_answer
from app.schemas import AptitudeSubmitRequest

def test_aptitude_question_seeding_structure():
    q = AptitudeQuestion(
        category="quantitative",
        difficulty="easy",
        question_text="Sample speed question",
        options=["A", "B", "C", "D"],
        correct_option=1,
        explanation="Speed formula"
    )
    assert q.category == "quantitative"
    assert q.correct_option == 1
    assert len(q.options) == 4
