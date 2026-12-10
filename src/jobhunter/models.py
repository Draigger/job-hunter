"""Data models for opportunities and the search log."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

NA = "N/A"
UNKNOWN = "UNKNOWN"

# Field name -> report column header (order defines the report column order).
OPPORTUNITY_COLUMNS: dict[str, str] = {
    "category": "Category",
    "title": "Title",
    "company": "Company/Client",
    "opportunity_type": "Opportunity Type",
    "employment_type": "Employment Type",
    "location": "Location",
    "remote_status": "Remote Status",
    "posted_date": "Posted Date",
    "application_deadline": "Application Deadline",
    "experience_required": "Experience Required",
    "experience_match": "Experience Match",
    "technical_match": "Technical Match",
    "salary": "Salary/Budget",
    "currency": "Currency",
    "required_skills": "Required Skills",
    "preferred_skills": "Preferred Skills",
    "description": "Job Description",
    "responsibilities": "Responsibilities",
    "qualifications": "Qualifications",
    "application_url": "Application URL",
    "source_url": "Source URL",
    "source_platform": "Source Platform",
    "status": "Status",
    "match_notes": "Match Notes",
    "retrieved_date": "Retrieved Date",
}

SEARCH_LOG_COLUMNS: dict[str, str] = {
    "search_time": "Search Time",
    "category": "Category",
    "query": "Search Query",
    "source": "Source",
    "result_count": "Result Count",
    "notes": "Notes",
}


class Opportunity(BaseModel):
    category: str
    title: str
    company: str = NA
    opportunity_type: str = "OTHER"
    employment_type: str = NA
    location: str = NA
    remote_status: str = UNKNOWN
    posted_date: str = UNKNOWN
    application_deadline: str = NA
    experience_required: str = NA
    experience_match: str = UNKNOWN
    technical_match: str = "LOW"
    salary: str = NA
    currency: str = NA
    required_skills: str = NA
    preferred_skills: str = NA
    description: str = NA
    responsibilities: str = NA
    qualifications: str = NA
    application_url: str
    source_url: str
    source_platform: str = NA
    status: str = UNKNOWN
    match_notes: str = NA
    retrieved_date: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))

    def to_row(self) -> dict[str, str]:
        return {header: getattr(self, field) for field, header in OPPORTUNITY_COLUMNS.items()}


class SearchLogEntry(BaseModel):
    search_time: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    category: str
    query: str
    source: str = "Tavily API"
    result_count: int = 0
    notes: str = ""

    def to_row(self) -> dict[str, object]:
        return {header: getattr(self, field) for field, header in SEARCH_LOG_COLUMNS.items()}
