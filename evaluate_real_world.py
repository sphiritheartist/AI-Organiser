"""Evaluate Ollama on a small, manually labelled set of messy notes."""
import argparse
import json
from pathlib import Path

from ai_handler import ExtractionError, parse_notes
from evaluate_samples import score_actions

FIXTURES = Path(__file__).parent / "evaluation" / "real_world.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum-f1", type=float, default=0)
    args = parser.parse_args()
    if not 0 <= args.minimum_f1 <= 1:
        parser.error("--minimum-f1 must be between 0 and 1")
    failed = False
    for case in json.loads(FIXTURES.read_text(encoding="utf-8")):
        try:
            report = score_actions(parse_notes(case["notes"]).actions, case["expected"])
        except (ExtractionError, ValueError) as exc:
            print(json.dumps({"case": case["name"], "error": str(exc)}))
            failed = True
            continue
        print(json.dumps({"case": case["name"], **report}))
        failed |= report["f1"] < args.minimum_f1
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
