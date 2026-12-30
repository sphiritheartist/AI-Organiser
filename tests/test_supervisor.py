import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import run_streamlit as supervisor


class SupervisorTests(unittest.TestCase):
    def test_restarts_after_exit_and_stops_on_request(self):
        with tempfile.TemporaryDirectory() as folder:
            runtime = Path(folder)
            stop = runtime / "stop"
            exited = Mock()
            exited.poll.return_value = 1
            exited.returncode = 1
            running = Mock()
            running.poll.return_value = None
            sleeps = []

            def sleep(seconds):
                sleeps.append(seconds)
                if len(sleeps) == 3:
                    stop.touch()

            with patch.multiple(supervisor, RUNTIME=runtime, STOP=stop, LOG=runtime / "streamlit.log"), \
                 patch.object(supervisor.subprocess, "Popen", side_effect=[exited, running]) as launch, \
                 patch.object(supervisor.time, "sleep", side_effect=sleep):
                supervisor.run()
            self.assertEqual(launch.call_count, 2)
            running.terminate.assert_called_once()
            self.assertIn("retrying", (runtime / "streamlit.log").read_text(encoding="utf-8"))
            self.assertFalse(stop.exists())
