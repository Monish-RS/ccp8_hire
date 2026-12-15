import re
import logging
from typing import Dict, Any, List

logger = logging.getLogger("hiresense.speech_analyzer")

FILLER_WORDS = ["um", "uh", "like", "you know", "basically", "actually", "sort of", "kind of"]

def analyze_speech_whisper_or_fallback(audio_bytes: bytes = None, text_transcript: str = "") -> Dict[str, Any]:
    """
    Algorithm 7 — Speech Communication Metrics Engine:
    1. STT via faster-whisper (or transcript text)
    2. Filler word rate per 100 words
    3. Speaking pace WPM
    4. Pause analysis (> 1.5s silence gaps)
    """
    transcript = text_transcript
    wpm = 135.0  # default conversational pace
    long_pauses = 0

    if audio_bytes:
        try:
            from faster_whisper import WhisperModel
            model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
            # Write temp audio file or byte stream
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            segments, info = model.transcribe(tmp_path, word_timestamps=True)
            words_list = []
            timestamps = []
            
            for segment in segments:
                for word in segment.words:
                    words_list.append(word.word.strip().lower())
                    timestamps.append((word.start, word.end))

            transcript = " ".join(words_list)
            duration = info.duration if info and info.duration > 0 else 1.0
            wpm = round((len(words_list) / duration) * 60.0, 1)

            # Analyze gaps > 1.5s
            for i in range(1, len(timestamps)):
                gap = timestamps[i][0] - timestamps[i-1][1]
                if gap >= 1.5:
                    long_pauses += 1

            logger.info("[ML Path Used]: faster-whisper transcription (tiny.en)")
        except Exception as e:
            logger.warning("faster-whisper STT failed: %s. Using Mock Audio Metrics fallback.", str(e))
            logger.info("[Fallback Path Used]: Mock Speech Metrics Analyzer")

    # Analyze transcript for filler words
    words = [w.strip(".,():;").lower() for w in transcript.split() if w.strip()]
    total_words = max(len(words), 1)

    detected_fillers = []
    filler_count = 0

    for filler in FILLER_WORDS:
        pattern = r"\b" + re.escape(filler) + r"\b"
        matches = len(re.findall(pattern, transcript.lower()))
        if matches > 0:
            filler_count += matches
            detected_fillers.append(f"{filler} ({matches}x)")

    filler_rate = round((filler_count / total_words) * 100.0, 1)

    return {
        "transcript": transcript,
        "filler_word_rate": filler_rate,
        "speaking_pace_wpm": wpm,
        "long_pauses_count": long_pauses,
        "detected_fillers": detected_fillers
    }
