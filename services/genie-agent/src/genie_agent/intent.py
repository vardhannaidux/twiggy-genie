"""Recognises a clear yes. Deliberately strict: a missed yes costs one more
click, while a wrong one costs an order nobody wanted."""

import re

# The message must contain one of these...
_YES = re.compile(
    r"\b(?:yes|yep|yeah|sure|ok|okay|haan|ha|theek hai|kardo|confirm(?:ed)?|go ahead|doit|"
    r"(?:place|order) (?:it|now)|place (?:the |my )?order)\b"
)
# ...and nothing except these words, so any condition, question or change is not a yes.
_FILLER = re.compile(
    r"yes|yep|yeah|sure|ok|okay|haan|ha|ji|theek|hai|kardo|confirm|confirmed|go|ahead|doit|it|place|order|now|"
    r"i|the|my|please|thanks|that|that's|thats|is|fine|good|great|perfect|looks|all|right"
)


# Common Hindi words in Latin letters that are neither English words nor dish names.
_HINGLISH = re.compile(
    r"\b(?:kuch|chahiye|hai|hain|hoon|nahi|nahin|mujhe|mera|meri|mere|aap|kya|aur|bina|andar|teekha|haan|theek|"
    r"karo|kardo|kar do|de do|mangwa|jagah|khana|khane|sasta|wala|accha|bhai|lekin|yaar|bhejo|dalna)\b",
    re.IGNORECASE,
)


# "from Spice House 7". Every restaurant name ends in a number.
_FROM_RESTAURANT = re.compile(
    r"\b(?:from|at)\s+((?:(?!under\b|below\b|within\b|for\b|in\b|max\b|with\b|and\b)[a-z']+\s+){1,4}\d+)\b",
    re.IGNORECASE,
)


def named_restaurant(text: str) -> str | None:
    found = _FROM_RESTAURANT.search(text)
    return " ".join(found[1].split()) if found else None


def reply_language(text: str, current: str) -> str:
    """Asked to match the user's language, the AI answered plain English in Hinglish. So code decides."""
    if re.search(r"[^\W\d_a-zA-Z\u00c0-\u024f]", text):
        return "the language and script of the user's last message"
    if _HINGLISH.search(text):
        return "Hinglish (Hindi in Latin letters)"
    # "ok", "two" or "Jeera Rice" do not say much, so the language stays.
    return "English" if len(re.findall(r"[a-zA-Z]+", text)) >= 3 else current


def is_clear_yes(text: str) -> bool:
    """True only if the whole message is a yes. "Yes but make it two" is not."""
    text = text.lower().replace("\u2019", "'")
    # Alone, "do" is Hindi for two: "haan do" asks for two portions and is not a plain yes.
    text = re.sub(r"\bdo it\b", "doit", re.sub(r"\b(?:kar|mangwa|de) do\b", "kardo", text))
    words = re.findall(r"[^\s.,!]+", text)
    return all(map(_FILLER.fullmatch, words)) and _YES.search(" ".join(words)) is not None


def agrees(text: str) -> bool:
    """A looser yes, for questions that cannot place an order, such as "Is ₹340 fine?"."""
    words = re.findall(r"[a-z']+", text.lower())
    starts_well = bool(words) and words[0] in {
        "yes",
        "yep",
        "yeah",
        "sure",
        "ok",
        "okay",
        "fine",
        "haan",
        "theek",
    }
    return is_clear_yes(text) or (
        starts_well
        and not {"no", "not", "don't", "dont", "but", "cheaper", "under", "nahi", "mat", "lekin", "sasta"}
        & set(words)
    )


def asks_to_cancel(text: str) -> bool:
    return re.search(r"\b(?:cancel|call off|radd|stop (?:the|my) order)\b", text, re.IGNORECASE) is not None
