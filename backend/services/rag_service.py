from backend.utils.citation_utils import citation
from backend.utils.text_processing import abstract_sentences, tokenize


def evidence_context(papers: list[dict]) -> list[dict]:
    """Return citation-linked abstract sentences as evidence context."""
    context = []
    for paper in papers:
        ref = citation(paper)
        for sentence in abstract_sentences(paper.get("abstract", "")):
            context.append({"text": sentence, "citation": ref, "url": paper.get("url", "")})
    return context


def topic_frequencies(papers: list[dict], limit: int = 8) -> list[dict]:
    counts = {}
    for paper in papers:
        terms = set(tokenize(f"{paper.get('title', '')} {paper.get('abstract', '')}"))
        for term in terms:
            counts[term] = counts.get(term, 0) + 1
    return [
        {"topic": term, "paper_count": count}
        for term, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]
    ]
