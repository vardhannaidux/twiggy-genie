"""Recognises a clear yes. Deliberately strict: a missed yes costs one more
click, while a wrong one costs an order nobody wanted."""

import re

# The message must contain one of these...
_YES = re.compile(
    r"\b(?:yes|yep|yeah|sure|ok|okay|haan|ha|confirm(?:ed)?|go ahead|do it|(?:place|order) (?:it|now)|"
    r"place (?:the |my )?order)\b"
)
# ...and nothing except these words, so any condition, question or change is not a yes.
_FILLER = re.compile(
    r"yes|yep|yeah|sure|ok|okay|haan|ha|confirm|confirmed|go|ahead|do|it|place|order|now|i|the|my|please|thanks|"
    r"that|that's|thats|is|fine|good|great|perfect|looks|all|right"
)


def is_clear_yes(text: str) -> bool:
    """True only if the whole message is a yes. "Yes but make it two" is not."""
    words = re.findall(r"[^\s.,!]+", text.lower().replace("\u2019", "'"))
    return all(map(_FILLER.fullmatch, words)) and _YES.search(" ".join(words)) is not None


def agrees(text: str) -> bool:
    """A looser yes, for questions that cannot place an order, such as "Is ₹340 fine?"."""
    words = re.findall(r"[a-z']+", text.lower())
    starts_well = bool(words) and words[0] in {"yes", "yep", "yeah", "sure", "ok", "okay", "fine", "haan"}
    return is_clear_yes(text) or (
        starts_well and not {"no", "not", "don't", "dont", "but", "cheaper", "under"} & set(words)
    )


def asks_to_cancel(text: str) -> bool:
    return re.search(r"\b(?:cancel|call off|stop (?:the|my) order)\b", text, re.IGNORECASE) is not None
