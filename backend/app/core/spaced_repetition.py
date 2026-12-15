import datetime
import logging
from typing import Dict, Any

logger = logging.getLogger("hiresense.spaced_repetition")

def calculate_sm2_schedule(
    evaluation_score: float,
    current_ease_factor: float = 2.5,
    current_interval: int = 1,
    current_repetitions: int = 0
) -> Dict[str, Any]:
    """
    Algorithm 5 — Spaced Repetition for Weak Topics (SM-2 Algorithm)
    """
    # Map 0.0 - 1.0 continuous evaluation score to 0 - 5 integer quality scale
    quality = int(round(max(0.0, min(1.0, evaluation_score)) * 5))

    if quality < 3:
        repetitions = 0
        interval = 1
    else:
        if current_repetitions == 0:
            interval = 1
        elif current_repetitions == 1:
            interval = 6
        else:
            interval = int(round(current_interval * current_ease_factor))
        repetitions = current_repetitions + 1

    # Update ease factor formula:
    # ease_factor = max(1.3, ease_factor + (0.1 - (5-quality)*(0.08+(5-quality)*0.02)))
    new_ease_factor = current_ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ease_factor = max(1.3, round(new_ease_factor, 2))

    next_review_at = datetime.datetime.utcnow() + datetime.timedelta(days=interval)

    logger.info(
        "SM-2 Update: Quality=%d | Reps=%d -> %d | Interval=%dd -> %dd | Ease=%.2f -> %.2f | Next=%s",
        quality, current_repetitions, repetitions, current_interval, interval,
        current_ease_factor, new_ease_factor, next_review_at.strftime("%Y-%m-%d")
    )

    return {
        "quality": quality,
        "repetitions": repetitions,
        "interval": interval,
        "ease_factor": new_ease_factor,
        "next_review_at": next_review_at
    }
