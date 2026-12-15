import pytest
from app.core.spaced_repetition import calculate_sm2_schedule

def test_sm2_schedule_high_quality_expands_interval():
    # Good score -> quality 5
    score = 0.95
    res1 = calculate_sm2_schedule(score, current_ease_factor=2.5, current_interval=1, current_repetitions=0)
    assert res1["quality"] == 5
    assert res1["interval"] == 1
    assert res1["repetitions"] == 1

    res2 = calculate_sm2_schedule(score, current_ease_factor=res1["ease_factor"], current_interval=res1["interval"], current_repetitions=res1["repetitions"])
    assert res2["interval"] == 6
    assert res2["repetitions"] == 2

def test_sm2_schedule_low_quality_resets_interval():
    # Poor score -> quality 1
    score = 0.2
    res = calculate_sm2_schedule(score, current_ease_factor=2.5, current_interval=14, current_repetitions=3)
    assert res["quality"] == 1
    assert res["interval"] == 1
    assert res["repetitions"] == 0
