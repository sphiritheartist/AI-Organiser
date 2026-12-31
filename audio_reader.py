"""Transcribe uploaded audio locally with an optional faster-whisper model."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from document_reader import MAX_FILE_BYTES, MAX_TEXT_CHARS

AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}


@lru_cache(maxsize=1)
def get_model():
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise ValueError("Install audio support with pip install -r requirements-audio.txt.") from exc
    return WhisperModel("base", device="cpu", compute_type="int8")


def transcribe_audio(filename: str, content: bytes, label_speakers: bool = False) -> str:
    if Path(filename).suffix.lower() not in AUDIO_EXTENSIONS:
        raise ValueError("Choose a WAV, MP3, M4A, OGG or FLAC recording.")
    if not content or len(content) > MAX_FILE_BYTES:
        raise ValueError("Choose a non-empty recording of 20 MB or less.")
    try:
        speakers = None
        if label_speakers:
            from speaker_reader import diarize_audio
            speakers = diarize_audio(content)
        model = get_model()
        segments, _ = model.transcribe(BytesIO(content), vad_filter=True, word_timestamps=label_speakers)
        parts = []
        for segment in segments:
            if segment.end > 1800:
                raise ValueError("Split recordings longer than 30 minutes into smaller files.")
            parts.append(segment)
        if speakers is not None:
            from speaker_reader import label_words
            transcript = label_words(parts, speakers)
        else:
            transcript = " ".join(segment.text.strip() for segment in parts).strip()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Could not transcribe the recording. Check the file and model download, then try again.") from exc
    if not transcript:
        raise ValueError("No speech was detected in the recording.")
    if len(transcript) > MAX_TEXT_CHARS:
        raise ValueError("Split this recording into smaller files before extracting actions.")
    return transcript
