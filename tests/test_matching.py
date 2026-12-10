import pytest

from jobhunter.matching import experience_match, parse_min_years, technical_match


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Experience: 2-5 yrs", "MATCH"),
        ("Requires 1 to 3 years of experience", "MATCH"),
        ("3+ years experience with React", "POSSIBLE"),
        ("Minimum 4 years", "POSSIBLE"),
        ("5+ years in Python", "ABOVE_TARGET"),
        ("Junior developer wanted", "MATCH"),
        ("Senior Engineer, LLM platform", "ABOVE_TARGET"),
        ("Build cool things", "UNKNOWN"),
    ],
)
def test_experience_match(text, expected):
    assert experience_match(text)[0] == expected


def test_parse_min_years_returns_phrase():
    years, phrase = parse_min_years("We need 2-4 years of Node.js")
    assert years == 2
    assert "2-4 years" in phrase


def test_technical_match_levels():
    skills = ["React", "Node.js", "Python", "Docker", "SQL"]
    level, found = technical_match("React, Node.js, Python and Docker on AWS", skills)
    assert level == "HIGH"
    assert found == ["React", "Node.js", "Python", "Docker"]
    assert technical_match("Python and SQL", skills)[0] == "MEDIUM"
    assert technical_match("Java only", skills)[0] == "LOW"


def test_technical_match_uses_word_boundaries():
    assert technical_match("JavaScript developer", ["Java"])[1] == []
