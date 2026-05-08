import asyncio
import logging
import os
from dataclasses import dataclass
import httpx

logger = logging.getLogger(__name__)

SEARCH_PROVIDER = os.getenv("SEARCH_PROVIDER", "duckduckgo")

@dataclass
class SearchResult:
    url: str
    title: str
    snippet: str

    def as_text(self):
        return f"• [{self.title}]({self.url})\n  {self.snippet}"

async def _search_ddg(query, count):
    from duckduckgo_search import DDGS
    def _sync():
        with DDGS() as ddgs:
            return list(ddgs.text(query, max_results=count))
    raw = await asyncio.to_thread(_sync)
    return [SearchResult(url=r.get("href", ""), title=r.get("title", ""), snippet=r.get("body", "")) for r in raw]

async def _search_serp(query, count):
    key = os.getenv("SERPAPI_KEY", "")
    params = {"q": query, "api_key": key, "num": count, "engine": "google"}
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get("https://serpapi.com/search", params=params)
        data = resp.json()
    return [SearchResult(url=r.get("link", ""), title=r.get("title", ""), snippet=r.get("snippet", "")) for r in data.get("organic_results", [])]

async def search(query, max_results=8, provider=None):
    prov = (provider or SEARCH_PROVIDER).lower()
    try:
        if prov == "duckduckgo":
            results = await _search_ddg(query, max_results)
        elif prov == "serpapi":
            results = await _search_serp(query, max_results)
        else:
            raise RuntimeError(f"Unknown provider: {prov}")
        return [r for r in results if r.url]
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return []

def format_results(results):
    return "\n\n".join(r.as_text() for r in results) if results else "No results."
