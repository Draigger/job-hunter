"""Candidate profile and per-category search configuration."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

import yaml
from pydantic import BaseModel


class Candidate(BaseModel):
    education: str = ""
    experience_years: float = 2
    locations: list[str] = []


class Category(BaseModel):
    name: str
    queries: list[str]
    fallback_queries: list[str] = []
    skills: list[str] = []


class Profile(BaseModel):
    candidate: Candidate
    categories: dict[str, Category]


def load_profile(path: Path | None = None) -> Profile:
    """Load a profile from ``path``, or the packaged default profile."""
    if path is None:
        text = resources.files("jobhunter").joinpath("data/profile.yaml").read_text("utf-8")
    else:
        text = Path(path).read_text(encoding="utf-8")
    return Profile.model_validate(yaml.safe_load(text))
