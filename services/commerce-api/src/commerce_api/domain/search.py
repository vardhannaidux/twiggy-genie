"""Matches search words against names."""

import re
from collections.abc import Iterable
from difflib import SequenceMatcher


def _words(text: str) -> set[str]:
    """Lower-case words without a plural s, so "biryanis" finds "Biryani"."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {word[:-1] if len(word) > 3 and word.endswith("s") else word for word in words}


def matches(query: str, *texts: str) -> bool:
    """True if every word of the query appears as a whole word."""
    return _words(query) <= _words(" ".join(texts))


def shared_words(query: str, text: str) -> int:
    return len(_words(query) & _words(text))


def similarity(query: str, name: str) -> float:
    """Restaurant names end in a unique number, so a shared number is strong evidence."""
    score = SequenceMatcher(None, query.lower(), name.lower()).ratio()
    numbers = set(re.findall(r"\d+", query)) & set(re.findall(r"\d+", name))
    return score + (0.5 if numbers else 0)


def most_similar(query: str, names: Iterable[tuple[str, str]], limit: int = 3) -> list[str]:
    """Ids of the closest names, best first. Unrelated names are left out."""
    scored = sorted(((similarity(query, name), id_) for id_, name in names), reverse=True)
    return [id_ for score, id_ in scored[:limit] if score >= 0.6]
