"""Duplicate detection and URL helpers."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from jobhunter.models import NA, Opportunity

_TRACKING_PARAMS = re.compile(r"^(utm_.*|ref|refid|trk|trackingid|src|source|fbclid|gclid)$", re.I)

# URL shapes that are search/category pages rather than a single listing.
_LISTING_PAGE_PATTERNS = [
    re.compile(r"-jobs-in-", re.I),
    re.compile(r"/jobs/?$", re.I),
    re.compile(r"/(search|q-|jobs/search|country/|category/|browse)", re.I),
    re.compile(r"[?&](q|keywords|query)=", re.I),
]


def canonical_url(url: str) -> str:
    parts = urlsplit(url.strip())
    host = parts.netloc.lower().removeprefix("www.")
    query = urlencode(
        sorted((k, v) for k, v in parse_qsl(parts.query) if not _TRACKING_PARAMS.match(k))
    )
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower() or "https", host, path, query, ""))


def is_listing_page(url: str) -> bool:
    """True when the URL looks like a search/category page, not an individual opportunity."""
    return any(p.search(url) for p in _LISTING_PAGE_PATTERNS)


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def dedupe(opportunities: list[Opportunity]) -> tuple[list[Opportunity], int]:
    """Remove duplicates by canonical URL, then by company + title.

    Returns (unique opportunities in original order, number removed).
    """
    seen_urls: set[str] = set()
    seen_keys: set[tuple[str, str]] = set()
    unique: list[Opportunity] = []
    for opp in opportunities:
        url_key = canonical_url(opp.application_url)
        name_key = (_norm(opp.company), _norm(opp.title))
        has_company = opp.company not in (NA, "")
        if url_key in seen_urls or (has_company and name_key in seen_keys):
            continue
        seen_urls.add(url_key)
        if has_company:
            seen_keys.add(name_key)
        unique.append(opp)
    return unique, len(opportunities) - len(unique)
