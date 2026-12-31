import tempfile
import unittest
from pathlib import Path

from ai_handler import ActionItem, ExtractionError, NoteExtraction
from evaluation_service import (load_cases, report_markdown, run_benchmark, save_report,
                                validate_models, list_reports)


class PerformanceTests(unittest.TestCase):
    def test_model_comparison_and_error_accounting(self):
        case = load_cases(["Ideas and completed work only"])[0]
        def extract(notes, *, model):
            if model == "broken":
                raise ExtractionError("Unavailable")
            return NoteExtraction(summary="No actions", project=None, actions=[])
        report = run_benchmark(["local", "broken"], [case["name"]], extractor=extract)
        good, bad = [m["summary"] for m in report["models"]]
        self.assertEqual(good["f1"], 1)
        self.assertEqual(bad["errors"], 1)
        self.assertIsNone(bad["f1"])
        self.assertIn("Unavailable", report_markdown(report))

    def test_mismatches_and_portable_reports(self):
        def extract(notes, *, model):
            return NoteExtraction(summary="Draft", project=None, actions=[
                ActionItem(title="Send catering", owner="Wrong", due_date=None, priority="medium")])
        report = run_benchmark(["local"], ["Interrupted planning call"], extractor=extract)
        summary = report["models"][0]["summary"]
        self.assertEqual(summary["unmatched_output"], 1)
        self.assertEqual(summary["missed"], 2)
        with tempfile.TemporaryDirectory() as folder:
            path = save_report(report, folder)
            self.assertEqual(list_reports(folder), [path])
            self.assertTrue(path.with_suffix(".md").exists())

    def test_recorded_and_model_validation(self):
        report = run_benchmark(recorded=True)
        self.assertEqual(report["source"], "recorded")
        self.assertIsNone(report["models"][0]["summary"]["mean_seconds"])
        with self.assertRaises(ValueError):
            validate_models(["gemma:cloud"])
        with self.assertRaises(ValueError):
            run_benchmark(["local"], ["missing case"])
