import pytest
import responses

from jobhunter.pipeline import run, source_platform, to_opportunity
from jobhunter.profile import load_profile
from jobhunter.search.tavily import TAVILY_SEARCH_URL, SearchResult, TavilyClient, TavilyError


@pytest.fixture
def profile():
    return load_profile()


def test_default_profile_has_five_categories(profile):
    assert set(profile.categories) == {"fullstack", "genai", "agentic", "magento", "wordpress"}


def test_to_opportunity_extracts_fields(profile):
    result = SearchResult(
        title="GenAI Engineer at Acme AI",
        url="https://wellfound.com/jobs/123-genai-engineer",
        content="Remote, full-time. 2-4 years. Python, LangChain, RAG and OpenAI APIs.",
    )
    opp = to_opportunity(result, profile.categories["genai"])
    assert opp.title == "GenAI Engineer"
    assert opp.company == "Acme AI"
    assert opp.opportunity_type == "JOB"
    assert opp.employment_type == "FULL-TIME"
    assert opp.remote_status == "Remote"
    assert opp.experience_match == "MATCH"
    assert opp.technical_match == "HIGH"
    assert opp.source_platform == "Wellfound"
    assert opp.status == "UNKNOWN"
    assert opp.posted_date == "UNKNOWN"


def test_source_platform_falls_back_to_host():
    assert source_platform("https://careers.example.org/x") == "careers.example.org"
    assert source_platform("https://in.linkedin.com/jobs/view/1") == "LinkedIn"


@responses.activate
def test_run_skips_listing_pages_and_stops_at_max(profile):
    results = [
        {"title": f"Dev {i}", "url": f"https://jobs.example.com/view/{i}", "content": "Python"}
        for i in range(4)
    ] + [
        {"title": "All jobs", "url": "https://www.naukri.com/python-jobs-in-remote", "content": ""}
    ]
    responses.post(TAVILY_SEARCH_URL, json={"results": results})

    out = run(TavilyClient("test-key"), profile, ["genai"], max_per_category=3)

    assert len(out.opportunities) == 3
    assert out.listing_pages_skipped == 1
    assert len(responses.calls) == 1  # target reached after the first query
    assert len(out.search_log) == 1


@responses.activate
def test_run_records_api_errors_and_continues(profile):
    responses.post(TAVILY_SEARCH_URL, status=401, json={"detail": "bad key"})
    out = run(TavilyClient("bad"), profile, ["magento"], max_per_category=5)
    assert out.opportunities == []
    assert len(out.errors) == 4  # 2 queries + 2 fallbacks, all failed
    assert all("ERROR" in e.notes for e in out.search_log)


def test_client_requires_key():
    with pytest.raises(ValueError):
        TavilyClient("")


@responses.activate
def test_client_raises_on_http_error():
    responses.post(TAVILY_SEARCH_URL, status=500, body="boom")
    with pytest.raises(TavilyError):
        TavilyClient("k").search("q")
