"""Conservative, explainable hints for human review of extracted actions."""
import re
from difflib import SequenceMatcher

from source_context import suggest_excerpt


def normalize_title(text):
    return " ".join(re.findall(r"[^\W_]+", (text or "").casefold()))


def similar_titles(first, second):
    first, second = normalize_title(first), normalize_title(second)
    if not first or not second:
        return False
    if first == second:
        return True
    a, b = set(first.split()), set(second.split())
    return min(len(a), len(b)) >= 3 and len(a & b) / len(a | b) >= 0.8 and SequenceMatcher(None, first, second).ratio() >= 0.85


def duplicate_matches(titles, tasks, replacing_note_id=None, linked_task_ids=None):
    """Return possible matches per action, including earlier draft actions."""
    matches = []
    for index, title in enumerate(titles):
        def is_linked(task):
            if replacing_note_id is None or task["note_id"] != replacing_note_id:
                return False
            if linked_task_ids is not None:
                return task.get("id") == linked_task_ids[index]
            return normalize_title(title) == normalize_title(task["title"])

        found = [task for task in tasks if similar_titles(title, task["title"]) and not is_linked(task)]
        found.extend({"title": previous, "draft_index": j} for j, previous in enumerate(titles[:index])
                     if similar_titles(title, previous))
        matches.append(found)
    return matches


def action_warnings(title, owner, body):
    """Flag weak text overlap and names absent from the source for review."""
    warnings = []
    excerpt = suggest_excerpt(title, body)
    title_words = set(normalize_title(title).split())
    excerpt_words = set(normalize_title(excerpt).split())
    if not excerpt or not title_words or len(title_words & excerpt_words) < min(2, len(title_words)):
        warnings.append("This action has little matching text in the note.")
    if owner and f" {normalize_title(owner)} " not in f" {normalize_title(body)} ":
        warnings.append("This owner name was not found in the note.")
    return warnings
