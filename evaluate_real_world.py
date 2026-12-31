"""Evaluate Ollama on a small, manually labelled set of messy notes."""
import argparse
import json
from pathlib import Path

from ai_handler import ExtractionError, NoteExtraction, parse_notes
from evaluate_samples import score_actions

FIXTURES = Path(__file__).parent / "evaluation" / "real_world.json"
RECORDINGS = FIXTURES.with_name("recorded_extraction.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum-f1", type=float, default=0)
    parser.add_argument("--recorded", action="store_true", help="Evaluate saved model responses without Ollama")
    parser.add_argument("--case", action="append", default=[], help="Run a named case; repeat to select more")
    parser.add_argument("--details", action="store_true", help="Include extracted actions for manual review")
    args = parser.parse_args()
    if not 0 <= args.minimum_f1 <= 1:
        parser.error("--minimum-f1 must be between 0 and 1")
    failed = False
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
    recordings = {}
    if args.recorded:
        recordings = {r["case"]: r for r in json.loads(RECORDINGS.read_text(encoding="utf-8"))}
        cases = [case for case in cases if case["name"] in recordings]
    if args.case:
        available = {case["name"] for case in cases}
        unknown = set(args.case) - available
        if unknown:
            parser.error("Unknown or unavailable case: " + ", ".join(sorted(unknown)))
        cases = [case for case in cases if case["name"] in args.case]
    for case in cases:
        try:
            result = (NoteExtraction.model_validate(recordings[case["name"]]["response"])
                      if args.recorded else parse_notes(case["notes"]))
            report = score_actions(result.actions, case["expected"])
        except (ExtractionError, ValueError) as exc:
            print(json.dumps({"case": case["name"], "error": str(exc)}))
            failed = True
            continue
        details = {"actions": [a.model_dump(mode="json") for a in result.actions]} if args.details else {}
        print(json.dumps({"case": case["name"], **report, **details}))
        failed |= report["f1"] < args.minimum_f1
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
