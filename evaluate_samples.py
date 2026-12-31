"""Evaluate local extraction against the bundled sample expectations."""
import argparse
import json
from pathlib import Path

from ai_handler import ExtractionError, parse_notes

EXPECTED = {
    1: [("introduction", "Maya", "2027-01-08"), ("wireframes", "Leo", "2027-01-10")],
    2: [("poll", "Sam", None), ("layout", None, None)],
    3: [("venue", "Priya", "2027-02-03"), ("attendee", None, None)],
}


def match_actions(actions, expected):
    """Match each action to at most one expected topic, in input order."""
    remaining = list(range(len(expected)))
    pairs = []
    for index, action in enumerate(actions):
        title = action.title.casefold()
        match = next((i for i in remaining if expected[i][0].casefold() in title), None)
        if match is not None:
            remaining.remove(match)
            pairs.append((index, match))
    return pairs


def score_actions(actions, expected):
    """Score topic, owner and date agreement on one-to-one matches."""
    pairs = match_actions(actions, expected)
    owner_matches = date_matches = 0
    for index, target in pairs:
        action, match = actions[index], expected[target]
        owner_matches += (action.owner or "").casefold() == (match[1] or "").casefold()
        date_matches += (action.due_date.isoformat() if action.due_date else None) == match[2]
    matches = len(pairs)
    precision = matches / len(actions) if actions else float(not expected)
    recall = matches / len(expected) if expected else float(not actions)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    return {"matched": matches, "expected": len(expected), "returned": len(actions),
            "precision": round(precision, 3), "recall": round(recall, 3), "f1": round(f1, 3),
            "correct_owners": owner_matches, "correct_dates": date_matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--minimum-f1", type=float, default=0, help="Fail if any sample falls below this score")
    args = parser.parse_args()
    if not 0 <= args.minimum_f1 <= 1:
        parser.error("--minimum-f1 must be between 0 and 1")
    failed = False
    root = Path(__file__).resolve().parent
    for number, expected in EXPECTED.items():
        try:
            notes = (root / f"sample_notes_{number}.txt").read_text(encoding="utf-8")
            report = score_actions(parse_notes(notes).actions, expected)
        except (ExtractionError, ValueError) as exc:
            print(f"Sample {number}: {exc}")
            failed = True
            continue
        print(json.dumps({"sample": number, **report}))
        failed |= report["f1"] < args.minimum_f1
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
