"""Curated example results for demos without an API call."""

from pathlib import Path

from ai_handler import ActionItem, NoteExtraction

SAMPLES = {
    "Team meeting": (
        "sample_notes_1.txt",
        "The team agreed to shorten the onboarding introduction and share revised wireframes.",
        "Atlas",
        [
            ("Rewrite the onboarding introduction", "Maya", "2027-01-08", "medium"),
            ("Send revised wireframes to the team", "Leo", "2027-01-10", "medium"),
        ],
    ),
    "Informal brainstorm": (
        "sample_notes_2.txt",
        "The team chose to try a newsletter poll and collect layout examples.",
        "Community newsletter",
        [
            ("Draft three poll questions", "Sam", None, "medium"),
            ("Collect examples of newsletter layouts", None, None, "medium"),
        ],
    ),
    "Voice transcript": (
        "sample_notes_3.txt",
        "The venue needs urgent confirmation and the attendee list needs to be sent to Jordan.",
        "Spring Meetup",
        [
            ("Confirm the venue", "Priya", "2027-02-03", "high"),
            ("Send the attendee list to Jordan", None, None, "medium"),
        ],
    ),
}


def load_sample(name):
    filename, summary, project, actions = SAMPLES[name]
    body = Path(__file__).with_name(filename).read_text(encoding="utf-8")
    result = NoteExtraction(
        summary=summary,
        project=project,
        actions=[ActionItem(title=t, owner=o, due_date=d, priority=p) for t, o, d, p in actions],
    )
    return body, result
