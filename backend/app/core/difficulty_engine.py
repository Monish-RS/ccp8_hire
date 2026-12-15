import math
import logging
from typing import List, Dict, Any, Optional

logger = logging.getLogger("hiresense.difficulty_engine")

K_FACTOR = 32.0
DEFAULT_RATING = 1200.0


def calculate_expected_score(candidate_rating: float, question_difficulty: float) -> float:
    """
    Calculate Elo expected performance score E in range (0, 1).
    E = 1 / (1 + 10^((D - S) / 400))
    """
    exponent = (question_difficulty - candidate_rating) / 400.0
    return 1.0 / (1.0 + math.pow(10.0, exponent))


def update_ratings(
    candidate_rating: float,
    question_difficulty: float,
    actual_score: float,
    k_factor: float = K_FACTOR
) -> Dict[str, float]:
    """
    Algorithm 3 Elo Rating Update Logic:
    S_new = S + K * (actual - expected)
    D_new = D + K * (expected - actual)
    """
    actual_score = max(0.0, min(1.0, actual_score))
    expected = calculate_expected_score(candidate_rating, question_difficulty)

    s_new = candidate_rating + k_factor * (actual_score - expected)
    d_new = question_difficulty + k_factor * (expected - actual_score)

    logger.info(
        "Elo Update: S_old=%.1f -> S_new=%.1f | D_old=%.1f -> D_new=%.1f | E=%.3f, Actual=%.3f",
        candidate_rating, s_new, question_difficulty, d_new, expected, actual_score
    )

    return {
        "candidate_rating_new": round(s_new, 1),
        "question_difficulty_new": round(d_new, 1),
        "expected_score": round(expected, 3),
        "rating_change": round(s_new - candidate_rating, 1)
    }


def select_next_question(
    candidate_topic_ratings: Dict[str, float],
    available_questions: List[Dict[str, Any]],
    asked_question_ids: List[int],
    target_topic_override: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Select next question by minimizing |S_candidate_topic - D_question|
    for the candidate's weakest topic or target topic.
    """
    unasked = [q for q in available_questions if q["id"] not in asked_question_ids]
    if not unasked:
        return None

    # Determine focus topic
    if target_topic_override and any(q["topic"] == target_topic_override for q in unasked):
        focus_topic = target_topic_override
    else:
        # Find weakest topic among available questions
        available_topics = set(q["topic"] for q in unasked)
        focus_topic = min(
            available_topics,
            key=lambda t: candidate_topic_ratings.get(t, DEFAULT_RATING)
        )

    topic_questions = [q for q in unasked if q["topic"] == focus_topic]
    if not topic_questions:
        topic_questions = unasked

    candidate_rating = candidate_topic_ratings.get(focus_topic, DEFAULT_RATING)

    # Select question closest in difficulty to candidate's topic rating
    best_question = min(
        topic_questions,
        key=lambda q: abs(candidate_rating - q.get("difficulty_rating", DEFAULT_RATING))
    )

    return best_question
