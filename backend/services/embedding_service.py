from backend.utils.text_processing import bm25_scores


def rank_papers(query: str, papers: list[dict]) -> list[dict]:
    """Rank retrieved records with BM25; no embedding model is implied."""
    documents = [f"{paper.get('title', '')} {paper.get('abstract', '')}" for paper in papers]
    scores = bm25_scores(query, documents)
    ranked = []
    for paper, score in zip(papers, scores):
        ranked.append({**paper, "relevance_score": round(score, 4), "ranking_method": "BM25"})
    return sorted(ranked, key=lambda paper: paper["relevance_score"], reverse=True)
