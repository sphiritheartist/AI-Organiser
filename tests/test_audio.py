import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from audio_reader import transcribe_audio


class AudioTests(unittest.TestCase):
    @patch("audio_reader.get_model")
    def test_transcript_joins_segments(self, model):
        model.return_value.transcribe.return_value = (
            iter([SimpleNamespace(text=" Hello ", end=1), SimpleNamespace(text="Team.", end=2)]), None
        )
        self.assertEqual(transcribe_audio("memo.wav", b"audio"), "Hello Team.")
        model.return_value.transcribe.assert_called_once()

    @patch("audio_reader.get_model")
    def test_no_speech_and_long_recordings(self, model):
        model.return_value.transcribe.return_value = (iter([]), None)
        with self.assertRaisesRegex(ValueError, "No speech"):
            transcribe_audio("memo.mp3", b"audio")
        model.return_value.transcribe.return_value = (iter([SimpleNamespace(text="Hello", end=1801)]), None)
        with self.assertRaisesRegex(ValueError, "30 minutes"):
            transcribe_audio("memo.mp3", b"audio")

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            transcribe_audio("notes.pdf", b"data")
        with self.assertRaises(ValueError):
            transcribe_audio("memo.wav", b"")
