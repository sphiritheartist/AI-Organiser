"""Optional local speaker diarization and transcript alignment."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / ".runtime" / "speaker-models"


@lru_cache(maxsize=1)
def get_diarizer():
    try:
        import sherpa_onnx as sherpa
    except ImportError as exc:
        raise ValueError("Install speaker labels with pip install -r requirements-speakers.txt.") from exc
    segmentation = MODEL_DIR / "segmentation.onnx"
    embedding = MODEL_DIR / "embedding.onnx"
    if not segmentation.is_file() or not embedding.is_file():
        raise ValueError("Download speaker models with python tools/download_speaker_models.py first.")
    config = sherpa.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(segmentation))),
        embedding=sherpa.SpeakerEmbeddingExtractorConfig(model=str(embedding)),
        clustering=sherpa.FastClusteringConfig(num_clusters=-1, threshold=0.5),
        min_duration_on=0.3, min_duration_off=0.5,
    )
    if not config.validate():
        raise ValueError("Speaker models could not be loaded. Download them again.")
    return sherpa.OfflineSpeakerDiarization(config)


def diarize_audio(content: bytes):
    diarizer = get_diarizer()
    try:
        from faster_whisper.audio import decode_audio
        samples = decode_audio(BytesIO(content), sampling_rate=diarizer.sample_rate)
        if len(samples) > diarizer.sample_rate * 1800:
            raise ValueError("Split recordings longer than 30 minutes into smaller files.")
        return list(diarizer.process(samples).sort_by_start_time())
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Could not separate speakers in this recording.") from exc


def label_words(segments, speakers):
    """Assign each word to the speaker with the greatest time overlap."""
    labels = {}
    for speaker in speakers:
        labels.setdefault(speaker.speaker, f"Speaker {len(labels) + 1}")
    lines = []
    for segment in segments:
        words = segment.words or []
        for word in words:
            overlap, speaker_id = max(
                ((max(0, min(word.end, s.end) - max(word.start, s.start)), s.speaker) for s in speakers),
                default=(0, None),
            )
            label = labels[speaker_id] if overlap > 0 else "Unassigned speaker"
            if lines and lines[-1][0] == label:
                lines[-1][1] += word.word
            else:
                lines.append([label, word.word])
    return "\n".join(f"{label}: {text.strip()}" for label, text in lines if text.strip())
