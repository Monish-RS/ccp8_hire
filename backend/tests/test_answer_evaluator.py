import pytest
from app.core.answer_evaluator import evaluate_answer_hybrid, compute_keyword_score

def test_keyword_score_computation():
    cand_ans = "FastAPI uses Pydantic models for validation and serialization."
    ref_ans = "FastAPI relies on Pydantic for request validation."
    required = ["Pydantic", "validation", "serialization"]

    res = compute_keyword_score(cand_ans, ref_ans, required)
    assert res["score"] >= 0.6
    assert "Pydantic" in res["concepts_identified"]

def test_evaluate_answer_hybrid_explainable():
    question = "Explain how FastAPI handles request validation."
    ref_ans = "FastAPI uses Python type hints and Pydantic models to validate request data, returning automatic 422 errors on validation failure."
    cand_ans = "FastAPI relies on standard Python type annotations and Pydantic models to parse and validate JSON payloads. If valid, it passes data to route handlers; otherwise it returns HTTP 422."

    eval_res = evaluate_answer_hybrid(question, ref_ans, cand_ans, ["Pydantic", "type hints", "validation"])
    
    assert 0.0 <= eval_res["final_score"] <= 1.0
    assert "semantic_score" in eval_res
    assert "keyword_score" in eval_res
    assert "rubric_score" in eval_res
    assert "feedback" in eval_res
    assert "rubric_breakdown" in eval_res["feedback"]
