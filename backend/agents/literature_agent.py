import asyncio

import httpx

from backend.config import MAX_SEARCH_RESULTS
from backend.services.embedding_service import rank_papers
from backend.services.europe_pmc_service import search_europe_pmc
from backend.services.pubmed_service import search_pubmed


async def search_literature(query: str, limit: int) -> dict:
    result_limit = min(limit, MAX_SEARCH_RESULTS)
    timeout = httpx.Timeout(20.0, connect=8.0)
    async with httpx.AsyncClient(timeout=timeout, headers={"User-Agent": "MEDI-SCOPE-AI/1.0"}) as client:
        responses = await asyncio.gather(
            search_pubmed(query, result_limit, client),
            search_europe_pmc(query, result_limit, client),
            return_exceptions=True,
        )

    papers = []
    source_status = {}
    for name, result in zip(("PubMed", "Europe PMC"), responses):
        if isinstance(result, Exception):
            source_status[name] = {"ok": False, "error": str(result)}
        else:
            source_status[name] = {"ok": True, "count": len(result)}
            papers.extend(result)
    if not any(status["ok"] for status in source_status.values()):
        raise RuntimeError("Both literature sources are unavailable. Please try again later.")

    unique = {}
    for paper in papers:
        key = (paper.get("doi") or "").lower() or (paper.get("pmid") or "").lower()
        key = key or paper.get("title", "").strip().lower()
        if not key:
            continue
        if key not in unique or (
            not unique[key].get("abstract") and paper.get("abstract")
        ):
            unique[key] = paper
    ranked = rank_papers(query, list(unique.values()))
    return {
        "papers": ranked[:result_limit],
        "sources": source_status,
        "retrieved_count": len(papers),
        "unique_count": len(unique),
    }
