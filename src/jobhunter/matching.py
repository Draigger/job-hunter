"""Rule-based experience and technical matching against the candidate profile."""

from __future__ import annotations

import re

from jobhunter.models import UNKNOWN

_RANGE = re.compile(r"(\d{1,2})\s*(?:-|–|to)\s*(\d{1,2})\s*\+?\s*(?:years?|yrs?)", re.I)
_PLUS = re.compile(r"(\d{1,2})\s*\+\s*(?:years?|yrs?)", re.I)
_MIN = re.compile(r"(?:minimum|min\.?|at least)\s*(?:of\s*)?(\d{1,2})\s*(?:years?|yrs?)", re.I)
_SINGLE = re.compile(r"(\d{1,2})\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)", re.I)

_JUNIOR = re.compile(
    r"\b(junior|entry[- ]level|fresher|graduate|intern(ship)?|mid[- ]level)\b", re.I
)
_SENIOR = re.compile(r"\b(senior|sr\.?|lead|principal|staff|architect|head of)\b", re.I)


def parse_min_years(text: str) -> tuple[int | None, str]:
    """Return (minimum years required, the matched phrase) or (None, "")."""
    for pattern in (_RANGE, _PLUS, _MIN, _SINGLE):
        match = pattern.search(text)
        if match:
            return int(match.group(1)), match.group(0)
    return None, ""


def experience_match(text: str) -> tuple[str, str]:
    """Classify a listing's experience requirement.

    Returns (MATCH | POSSIBLE | ABOVE_TARGET | UNKNOWN, requirement text or N/A).
    Thresholds follow the candidate profile of roughly 2 years:
    under 3 years -> MATCH, 3-4 -> POSSIBLE, 5+ -> ABOVE_TARGET.
    """
    years, phrase = parse_min_years(text)
    if years is not None:
        if years < 3:
            return "MATCH", phrase
        if years < 5:
            return "POSSIBLE", phrase
        return "ABOVE_TARGET", phrase
    if _JUNIOR.search(text):
        return "MATCH", _JUNIOR.search(text).group(0)
    if _SENIOR.search(text):
        return "ABOVE_TARGET", _SENIOR.search(text).group(0)
    return UNKNOWN, "N/A"


def matched_skills(text: str, skills: list[str]) -> list[str]:
    found = []
    for skill in skills:
        pattern = r"(?<![\w])" + re.escape(skill) + r"(?![\w])"
        if re.search(pattern, text, re.I):
            found.append(skill)
    return found


def technical_match(text: str, skills: list[str]) -> tuple[str, list[str]]:
    """Return (HIGH | MEDIUM | LOW, matched skills)."""
    found = matched_skills(text, skills)
    if len(found) >= 4:
        level = "HIGH"
    elif len(found) >= 2:
        level = "MEDIUM"
    else:
        level = "LOW"
    return level, found


def match_notes(exp_level: str, tech_level: str, found: list[str]) -> str:
    skills = ", ".join(found) if found else "no profile skills found in the listing text"
    note = f"{tech_level.title()} technical match ({skills})."
    if exp_level == "ABOVE_TARGET":
        note += " Requires substantially more experience than the profile."
    elif exp_level == "POSSIBLE":
        note += " Experience slightly above target; apply if skills align."
    elif exp_level == UNKNOWN:
        note += " Experience requirement not stated in the search snippet."
    return note
