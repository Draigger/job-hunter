"""Minimal client for the Tavily search API."""

from __future__ import annotations

import requests
from pydantic import BaseModel

TAVILY_SEARCH_URL = "https://api.tavily.com/search"


class TavilyError(RuntimeError):
    """Raised when the Tavily API returns an error or cannot be reached."""


class SearchResult(BaseModel):
    title: str = ""
    url: str
    content: str = ""
    published_date: str | None = None
    score: float | None = None


class TavilyClient:
    def __init__(
        self,
        api_key: str,
        *,
        search_depth: str = "advanced",
        timeout: float = 30.0,
        session: requests.Session | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("A Tavily API key is required (set TAVILY_API_KEY).")
        self._api_key = api_key
        self._search_depth = search_depth
        self._timeout = timeout
        self._session = session or requests.Session()

    def search(self, query: str, max_results: int = 10) -> list[SearchResult]:
        payload = {
            "api_key": self._api_key,
            "query": query,
            "search_depth": self._search_depth,
            "max_results": max_results,
        }
        try:
            response = self._session.post(TAVILY_SEARCH_URL, json=payload, timeout=self._timeout)
        except requests.RequestException as exc:
            raise TavilyError(f"Could not reach Tavily: {exc}") from exc
        if response.status_code != 200:
            raise TavilyError(f"Tavily returned HTTP {response.status_code}: {response.text[:200]}")
        results = response.json().get("results", [])
        return [SearchResult.model_validate(item) for item in results if item.get("url")]
