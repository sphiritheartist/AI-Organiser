import unittest
from types import SimpleNamespace as Item

from speaker_reader import label_words


class SpeakerTests(unittest.TestCase):
    def test_aligns_words_and_keeps_unknown_speech(self):
        speakers = [Item(start=0, end=2, speaker=4), Item(start=2, end=4, speaker=8)]
        words = [Item(start=0, end=1, word="Hello"), Item(start=1, end=2, word=" there"),
                 Item(start=2, end=3, word="Hi"), Item(start=5, end=6, word="Bye")]
        result = label_words([Item(words=words)], speakers)
        self.assertEqual(result, "Speaker 1: Hello there\nSpeaker 2: Hi\nUnassigned speaker: Bye")

    def test_empty_words(self):
        self.assertEqual(label_words([Item(words=None)], []), "")
