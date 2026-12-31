"""Find a possible source sentence for a proposed action during review."""
import re

from date_resolver import resolve_due_date

_STOP_WORDS = set("a an and are as at be by for from in is it of on or the to will with should must please".split())


def _words(text):
    return {word for word in re.findall(r"[\w]+", text.casefold())
            if len(word) > 2 and word not in _STOP_WORDS}


def suggest_excerpt(title, body):
    """Return the best overlapping sentence, or None when no words match.

    This is a review hint and does not establish that the action is supported.
    """
    keywords = _words(title)
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", body) if part.strip()]
    if not keywords or not sentences:
        return None
    scored = [(len(keywords & _words(sentence)), sentence) for sentence in sentences]
    score, sentence = max(scored, key=lambda item: item[0])
    if not score:
        return None
    return sentence if len(sentence) <= 350 else sentence[:347] + "…"


def find_explicit_date(title, body):
    """Recover an ISO date only from a uniquely matching local clause.

    Leave corrections and ties for the reviewer to resolve.
    """
    if re.search(r"\b(correction|instead|rescheduled|changed)\b", body, re.IGNORECASE):
        return None
    keywords = _words(title)
    candidates = []
    for clause in re.split(r"(?<=[.!?])\s+|[\n;]+|\s+and\s+", body, flags=re.IGNORECASE):
        dates = re.findall(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)", clause)
        score = len(keywords & _words(clause))
        if len(dates) == 1 and score >= 2:
            resolved = resolve_due_date(dates[0])
            if resolved:
                candidates.append((score, resolved))
    if not candidates:
        return None
    best = max(score for score, _ in candidates)
    dates = {value for score, value in candidates if score == best}
    return dates.pop() if len(dates) == 1 else None
