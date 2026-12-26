from itertools import combinations

from backend.utils.text_processing import tokenize


def compare_papers(papers: list[dict]) -> dict:
    pairwise = []
    for left, right in combinations(papers, 2):
        left_terms = set(tokenize(f"{left.get('title', '')} {left.get('abstract', '')}"))
        right_terms = set(tokenize(f"{right.get('title', '')} {right.get('abstract', '')}"))
        union = left_terms | right_terms
        similarity = len(left_terms & right_terms) / len(union) if union else 0.0
        pairwise.append({
            "left_title": left.get("title", "Title not reported"),
            "right_title": right.get("title", "Title not reported"),
            "lexical_similarity": round(similarity, 3),
            "shared_terms": sorted(left_terms & right_terms)[:12],
            "interpretation": "Lexical overlap only; this is not semantic similarity or a clinical contradiction assessment.",
            "left_url": left.get("url", ""),
            "right_url": right.get("url", ""),
        })
    return {
        "pairs": pairwise,
        "study_count": len(papers),
        "comparison_method": "Jaccard overlap of abstract/title terms",
        "caution": "Similar or different wording does not establish agreement or contradiction in study findings.",
    }
