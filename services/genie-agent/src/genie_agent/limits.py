"""Limits the user states in chat, such as "under 300" or "no peanuts".

Plain code reads them, not the AI, so a limit still holds if the AI forgets it.
Chat limits only add to the saved profile. They can never loosen it.
"""

import re
from collections.abc import Iterable

from pydantic import BaseModel
from twiggy_shared.normalise import normalise_allergens
from twiggy_shared.vocabulary import Allergen, Diet

# Smaller numbers are ratings, spice levels or typing mistakes, not budgets.
_SMALLEST_BUDGET = 20
_AT_MOST = r"(?:under|below|within|less than|not more than|at most|max(?:imum)?(?: of)?|up ?to)"
# The first lookahead stops "under 30 minutes" from being read as "under 3".
_TOTAL = re.compile(
    rf"\b(?:{_AT_MOST}|budget(?: is| of|:)?)\s*(?:₹|rs\.?|inr|rupees)?\s*(\d[\d,]*)(?![\d,])"
    r"(?!\s*(?:min|hour|hr|km|star|dish|item|people|person|each|per\b|a head))",
    re.IGNORECASE,
)
_MINUTES = re.compile(rf"\b(?:{_AT_MOST}|in|by)\s+(\d{{1,3}})\s*-?\s*min(?:ute)?s?\b", re.IGNORECASE)
_NO_BUDGET = re.compile(
    r"\b(?:no (?:budget|price|money) limit|(?:forget|ignore|drop) the (?:budget|limit)|any price)\b", re.I
)

_WORD = r"[a-z]+(?:[ -]nuts?)?"
_LIST = rf"({_WORD}(?:\s*(?:,|and|or|&)\s*(?:no\s+)?{_WORD})*)"
_AVOID = re.compile(
    r"\b(?:no|without|avoid|allergic to|allergy to|allerg(?:y|ies):?|intolerant to|"
    r"(?:can'?t|cannot|don'?t|do not) (?:eat|have|want|like|add))\s+"
    rf"(?:any\s+|eating\s+)?{_LIST}",
    re.IGNORECASE,
)
_FREE = re.compile(rf"\b({_WORD})[ -]free\b", re.IGNORECASE)
_ALLERGY = re.compile(rf"\b({_WORD}) allergy\b", re.IGNORECASE)

# A diet stated as a fact about the person holds for the whole conversation. A passing
# mention ("a veg thali") holds until they ask for something it rules out.
_PERSONAL = re.compile(r"\b(?:i am|i'?m|we are|we'?re|strictly|only|pure)\b[^.,;!?]{0,20}$", re.IGNORECASE)
_DIETS = [
    (re.compile(r"\bjain\b", re.I), Diet.JAIN),
    (re.compile(r"(?<!non-)(?<!non )(?<!not )(?<!not a )\bveg(?:etarian)?\b", re.I), Diet.VEG),
    (re.compile(r"\beggetarian\b", re.I), Diet.EGGETARIAN),
]
_NOT_VEG = re.compile(
    r"\b(?:non[ -]?veg(?:etarian)?|chicken|mutton|keema|meat|fish|prawns?|eggs?)\b", re.IGNORECASE
)
_STRICTNESS = [Diet.NONVEG, Diet.EGGETARIAN, Diet.VEG, Diet.JAIN]


def stricter(first: Diet | None, second: Diet | None) -> Diet | None:
    known = [diet for diet in (first, second) if diet]
    return max(known, key=_STRICTNESS.index, default=None)


class Limits(BaseModel):
    max_total: int | None = None
    max_eta_minutes: int | None = None
    diet: Diet | None = None
    diet_is_personal: bool = False
    avoid: list[Allergen] = []

    def updated_from(self, text: str) -> "Limits":
        """A new number replaces the old one. Things to avoid only add up."""
        limits = self.model_copy(deep=True)
        if _NO_BUDGET.search(text):
            limits.max_total = None
        if (found := _TOTAL.search(text)) and (total := int(found[1].replace(",", ""))) >= _SMALLEST_BUDGET:
            limits.max_total = total
        if found := _MINUTES.search(text):
            limits.max_eta_minutes = int(found[1]) or None
        limits._update_diet(text)
        limits.avoid = sorted({*self.avoid, *_things_to_avoid(text)})
        return limits

    def _update_diet(self, text: str) -> None:
        wants_other = _NOT_VEG.search(_AVOID.sub("", text)) is not None
        for rule, diet in _DIETS:
            if not (found := rule.search(text)):
                continue
            if _PERSONAL.search(text[: found.start()]):
                self.diet = stricter(self.diet if self.diet_is_personal else None, diet)
                self.diet_is_personal = True
            elif not self.diet_is_personal:
                self.diet = None if wants_other else diet
            return
        if wants_other and not self.diet_is_personal:
            self.diet = None

    def conflicts(self, veg_type: str, jain_friendly: bool, allergens: Iterable[str]) -> list[str]:
        """Why a dish breaks these limits. Empty if it does not."""
        reasons = [f"contains {allergen}" for allergen in allergens if allergen in self.avoid]
        allowed = {
            None: True,
            Diet.NONVEG: True,
            Diet.EGGETARIAN: veg_type in {"veg", "egg"},
            Diet.VEG: veg_type == "veg",
            Diet.JAIN: veg_type == "veg" and jain_friendly,
        }
        if not allowed[self.diet]:
            reasons.append(f"is not {self.diet}")
        return reasons

    def describe(self) -> str:
        parts = []
        if self.max_total:
            parts.append(f"order total at most ₹{self.max_total}")
        if self.max_eta_minutes:
            parts.append(f"delivery within {self.max_eta_minutes} minutes")
        if self.diet:
            parts.append(f"{self.diet} food only")
        if self.avoid:
            parts.append(f"no {', '.join(self.avoid)}")
        return "; ".join(parts) or "none"


def _things_to_avoid(text: str) -> set[Allergen]:
    phrases = [m[1] for rule in (_AVOID, _FREE, _ALLERGY) for m in rule.finditer(text)]
    words = [
        re.sub(r"^no\s+", "", word.strip())
        for phrase in phrases
        for word in re.split(r",|&|\band\b|\bor\b", phrase, flags=re.IGNORECASE)
    ]
    # Only words we recognise as allergens. "No onions" is a wish the data cannot answer,
    # and is left to the AI to be honest about.
    return {Allergen(allergen) for word in words for allergen in normalise_allergens([word]).known}
