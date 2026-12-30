import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from ai_handler import ActionItem, ExtractionError, parse_notes


class ExtractionTests(unittest.TestCase):
    def test_unnamed_first_person_owner(self):
        action = ActionItem(title="Send the list", owner="I", due_date=None, priority="medium")
        self.assertIsNone(action.owner)

    @patch("ai_handler.urlopen")
    def test_valid_response(self, request):
        content = json.dumps({
            "summary": "Send the report.",
            "project": None,
            "actions": [{"title": "Send report", "owner": None, "due_date": None, "priority": "medium"}],
        })
        request.return_value = io.BytesIO(json.dumps({"message": {"content": content}}).encode())
        result = parse_notes("Send the report.")
        self.assertEqual(result.actions[0].title, "Send report")
        payload = json.loads(request.call_args.args[0].data)
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["format"]["type"], "object")

    @patch("ai_handler.urlopen", side_effect=URLError("offline"))
    def test_local_server_unavailable(self, request):
        with self.assertRaises(ExtractionError) as error:
            parse_notes("Send the report.")
        self.assertEqual(error.exception.code, "unavailable")
        self.assertTrue(error.exception.retryable)

    @patch("ai_handler.urlopen", side_effect=HTTPError("local", 404, "missing", {}, None))
    def test_missing_model_is_not_retried(self, request):
        with self.assertRaises(ExtractionError) as error:
            parse_notes("Send the report.")
        self.assertEqual(error.exception.code, "model_missing")
        self.assertFalse(error.exception.retryable)

    @patch("ai_handler.urlopen", side_effect=TimeoutError())
    def test_timeout_is_reported(self, request):
        with self.assertRaises(ExtractionError) as error:
            parse_notes("Send the report.")
        self.assertEqual(error.exception.code, "timeout")

    @patch("ai_handler.urlopen")
    def test_invalid_model_output(self, request):
        request.return_value = io.BytesIO(b'{"message":{"content":"{}"}}')
        with self.assertRaises(ExtractionError):
            parse_notes("Send the report.")
