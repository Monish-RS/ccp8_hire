import pytest
from app.models import Assessment, AssessmentResponse

def test_assessment_models_structure():
    a = Assessment(
        user_id=1,
        target_role="Backend Engineer",
        status="in_progress",
        section_scores={"community": 80.0, "aptitude": 100.0, "dsa": 75.0, "technical": 85.0}
    )
    assert a.target_role == "Backend Engineer"
    assert a.section_scores["aptitude"] == 100.0

def test_assessment_response_structure():
    ar = AssessmentResponse(
        assessment_id=1,
        user_id=1,
        section_type="aptitude",
        question_id=1,
        user_answer="Option B",
        is_correct=True,
        score=1.0,
        evaluation_details={"explanation": "Speed formula"}
    )
    assert ar.section_type == "aptitude"
    assert ar.is_correct is True
    assert ar.score == 1.0
