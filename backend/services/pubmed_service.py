import xml.etree.ElementTree as ET

import httpx

from backend.config import PUBMED_API_KEY, PUBMED_EMAIL


BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _text(element, path: str) -> str:
    found = element.find(path)
    return " ".join("".join(found.itertext()).split()) if found is not None else ""


def _publication_date(article) -> str:
    for path in (".//PubDate", ".//ArticleDate"):
        date_node = article.find(path)
        if date_node is not None:
            parts = [date_node.findtext(tag, "") for tag in ("Year", "Month", "Day")]
            if parts[0]:
                return "-".join(part for part in parts if part)
            medline = date_node.findtext("MedlineDate", "")
            if medline:
                return medline
    return ""


async def search_pubmed(query: str, limit: int, client: httpx.AsyncClient) -> list[dict]:
    common = {"tool": "medi_scope_ai"}
    if PUBMED_EMAIL:
        common["email"] = PUBMED_EMAIL
    if PUBMED_API_KEY:
        common["api_key"] = PUBMED_API_KEY

    response = await client.get(
        f"{BASE_URL}/esearch.fcgi",
        params={**common, "db": "pubmed", "term": query, "retmax": limit, "retmode": "json"},
    )
    response.raise_for_status()
    ids = response.json().get("esearchresult", {}).get("idlist", [])
    if not ids:
        return []

    response = await client.get(
        f"{BASE_URL}/efetch.fcgi",
        params={**common, "db": "pubmed", "id": ",".join(ids), "retmode": "xml"},
    )
    response.raise_for_status()
    root = ET.fromstring(response.text)
    papers = []
    for article in root.findall(".//PubmedArticle"):
        medline = article.find(".//MedlineCitation")
        if medline is None:
            continue
        pmid = _text(medline, "PMID")
        title = _text(medline, ".//ArticleTitle")
        authors = []
        for author in medline.findall(".//AuthorList/Author"):
            name = " ".join(filter(None, [
                author.findtext("ForeName", ""),
                author.findtext("LastName", ""),
                author.findtext("CollectiveName", ""),
            ])).strip()
            if name:
                authors.append(name)
        abstract_parts = [
            " ".join("".join(part.itertext()).split())
            for part in medline.findall(".//Abstract/AbstractText")
        ]
        doi = next(
            (item.text for item in article.findall(".//ArticleId") if item.get("IdType") == "doi"),
            "",
        )
        papers.append({
            "source": "PubMed",
            "title": title,
            "authors": authors,
            "abstract": " ".join(part for part in abstract_parts if part),
            "publication_date": _publication_date(article),
            "journal": _text(medline, ".//Journal/Title"),
            "doi": doi,
            "pmid": pmid,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
        })
    return papers
