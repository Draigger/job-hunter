"""Search -> normalize -> dedupe -> match pipeline."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from jobhunter.dedupe import canonical_url, dedupe, is_listing_page
from jobhunter.matching import experience_match, match_notes, technical_match
from jobhunter.models import NA, UNKNOWN, Opportunity, SearchLogEntry
from jobhunter.profile import Category, Profile
from jobhunter.search.tavily import SearchResult, TavilyClient, TavilyError

_PLATFORMS = {
    "linkedin.com": "LinkedIn",
    "naukri.com": "Naukri",
    "indeed.com": "Indeed",
    "wellfound.com": "Wellfound",
    "upwork.com": "Upwork",
    "freelancer.com": "Freelancer",
    "glassdoor.com": "Glassdoor",
    "remoterocketship.com": "Remote Rocketship",
    "instahyre.com": "Instahyre",
    "foundit.in": "Foundit",
}

_TYPE_KEYWORDS = [
    ("INTERNSHIP", re.compile(r"\binternship|\bintern\b", re.I)),
    ("FREELANCE", re.compile(r"\bfreelanc", re.I)),
    ("CONTRACT", re.compile(r"\bcontract(ual|or)?\b", re.I)),
    ("PART-TIME", re.compile(r"\bpart[- ]time\b", re.I)),
    ("FULL-TIME", re.compile(r"\bfull[- ]time\b", re.I)),
]
_REMOTE = re.compile(r"\bremote\b|work from home|\bwfh\b", re.I)
_HYBRID = re.compile(r"\bhybrid\b", re.I)
_ONSITE = re.compile(r"\bon[- ]?site\b|in[- ]office", re.I)
_TITLE_AT = re.compile(r"^(?P<title>.+?)\s+(?:at|@)\s+(?P<company>[^|\-–]+)", re.I)


@dataclass
class RunResult:
    opportunities: list[Opportunity] = field(default_factory=list)
    search_log: list[SearchLogEntry] = field(default_factory=list)
    duplicates_removed: int = 0
    listing_pages_skipped: int = 0
    errors: list[str] = field(default_factory=list)


def source_platform(url: str) -> str:
    host = urlsplit(url).netloc.lower().removeprefix("www.")
    for domain, name in _PLATFORMS.items():
        if host == domain or host.endswith("." + domain):
            return name
    return host or NA


def _opportunity_type(text: str) -> tuple[str, str]:
    """Return (opportunity type, employment type) from keywords; never guesses."""
    for label, pattern in _TYPE_KEYWORDS:
        if pattern.search(text):
            if label in ("FULL-TIME", "PART-TIME"):
                return "JOB", label
            return label, NA
    return "OTHER", NA


def _remote_status(text: str) -> str:
    if _HYBRID.search(text):
        return "Hybrid"
    if _REMOTE.search(text):
        return "Remote"
    if _ONSITE.search(text):
        return "On-site"
    return UNKNOWN


def _split_title(raw: str) -> tuple[str, str]:
    raw = raw.strip()
    match = _TITLE_AT.match(raw)
    if match:
        return match.group("title").strip(), match.group("company").strip()
    return raw, NA


def to_opportunity(result: SearchResult, category: Category) -> Opportunity:
    text = f"{result.title}\n{result.content}"
    title, company = _split_title(result.title)
    opp_type, employment = _opportunity_type(text)
    exp_level, exp_text = experience_match(text)
    tech_level, found = technical_match(text, category.skills)
    snippet = " ".join(result.content.split())
    return Opportunity(
        category=category.name,
        title=title or NA,
        company=company,
        opportunity_type=opp_type,
        employment_type=employment,
        remote_status=_remote_status(text),
        posted_date=result.published_date or UNKNOWN,
        experience_required=exp_text,
        experience_match=exp_level,
        technical_match=tech_level,
        required_skills=", ".join(found) if found else NA,
        description=(snippet[:400] + "...") if len(snippet) > 400 else (snippet or NA),
        application_url=result.url,
        source_url=result.url,
        source_platform=source_platform(result.url),
        status=UNKNOWN,  # a search snippet is not proof the listing is still open
        match_notes=match_notes(exp_level, tech_level, found),
    )


def run_category(
    client: TavilyClient,
    category: Category,
    *,
    max_results: int,
    results_per_query: int,
    allow_listing_pages: bool = False,
    seen_urls: set[str] | None = None,
) -> RunResult:
    """Search one category: primary queries first, fallbacks only if still short."""
    out = RunResult()
    seen_urls = seen_urls if seen_urls is not None else set()
    collected: list[Opportunity] = []

    for query in [*category.queries, *category.fallback_queries]:
        if len(collected) >= max_results:
            break
        try:
            results = client.search(query, max_results=results_per_query)
        except TavilyError as exc:
            out.errors.append(f"{category.name}: {exc}")
            out.search_log.append(
                SearchLogEntry(category=category.name, query=query, notes=f"ERROR: {exc}")
            )
            continue

        skipped = 0
        for result in results:
            if not allow_listing_pages and is_listing_page(result.url):
                skipped += 1
                continue
            collected.append(to_opportunity(result, category))
        out.listing_pages_skipped += skipped

        collected, removed = dedupe(collected)
        # also drop anything already collected in another category
        fresh = [o for o in collected if canonical_url(o.application_url) not in seen_urls]
        removed += len(collected) - len(fresh)
        collected = fresh
        out.duplicates_removed += removed
        out.search_log.append(
            SearchLogEntry(
                category=category.name,
                query=query,
                result_count=len(results),
                notes=f"kept so far: {len(collected)}; skipped {skipped} search/category "
                f"pages; removed {removed} duplicates",
            )
        )

    out.opportunities = collected[:max_results]
    seen_urls.update(canonical_url(o.application_url) for o in out.opportunities)
    return out


def run(
    client: TavilyClient,
    profile: Profile,
    category_keys: list[str],
    *,
    max_per_category: int = 5,
    results_per_query: int = 10,
    allow_listing_pages: bool = False,
) -> RunResult:
    total = RunResult()
    seen: set[str] = set()
    for key in category_keys:
        part = run_category(
            client,
            profile.categories[key],
            max_results=max_per_category,
            results_per_query=results_per_query,
            allow_listing_pages=allow_listing_pages,
            seen_urls=seen,
        )
        total.opportunities.extend(part.opportunities)
        total.search_log.extend(part.search_log)
        total.duplicates_removed += part.duplicates_removed
        total.listing_pages_skipped += part.listing_pages_skipped
        total.errors.extend(part.errors)
    return total
