import re
from html import unescape

import httpx


BASE_URL = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"


def _clean_abstract(text: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", unescape(text or "")).split())


async def search_europe_pmc(query: str, limit: int, client: httpx.AsyncClient) -> list[dict]:
    response = await client.get(
        BASE_URL,
        params={"query": query, "format": "json", "pageSize": limit, "resultType": "core"},
    )
    response.raise_for_status()
    results = response.json().get("resultList", {}).get("result", [])
    papers = []
    for item in results:
        pmid = item.get("pmid", "")
        doi = item.get("doi", "")
        author_string = item.get("authorString", "")
        papers.append({
            "source": "Europe PMC",
            "title": item.get("title", ""),
            "authors": [name.strip() for name in author_string.split(",") if name.strip()],
            "abstract": _clean_abstract(item.get("abstractText", "")),
            "publication_date": item.get("firstPublicationDate", ""),
            "journal": item.get("journalTitle", ""),
            "doi": doi,
            "pmid": pmid,
            "url": (
                f"https://doi.org/{doi}" if doi
                else f"https://europepmc.org/article/MED/{pmid}" if pmid
                else item.get("pmcid", "") and f"https://europepmc.org/articles/{item['pmcid']}"
            ),
        })
    return papers
