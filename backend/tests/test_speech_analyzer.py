import pytest
from app.core.speech_analyzer import analyze_speech_whisper_or_fallback

def test_speech_analyzer_text_metrics():
    transcript = "Um, like, basically, Python is an interpreted language, you know."
    metrics = analyze_speech_whisper_or_fallback(text_transcript=transcript)

    assert metrics["filler_word_rate"] > 0
    assert len(metrics["detected_fillers"]) >= 2
    assert "speaking_pace_wpm" in metrics
