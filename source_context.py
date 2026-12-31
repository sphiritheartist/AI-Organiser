"""Find a possible source sentence for a proposed action during review."""
import re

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
