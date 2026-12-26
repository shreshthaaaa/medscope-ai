import math
import re
from collections import Counter


STOPWORDS = {
    "about", "after", "again", "against", "also", "among", "been", "before",
    "between", "both", "could", "does", "during", "each", "from", "further",
    "have", "having", "into", "more", "most", "other", "over", "same", "should",
    "some", "such", "than", "that", "their", "there", "these", "they", "this",
    "those", "through", "under", "until", "very", "were", "what", "when",
    "where", "which", "while", "with", "would", "using", "study", "studies",
    "research", "results", "conclusion", "conclusions", "background", "methods",
    "patients", "patient", "group", "groups", "among", "significant",
}


def tokenize(text: str) -> list[str]:
    return [
        token for token in re.findall(r"[a-zA-Z0-9]+", (text or "").lower())
        if len(token) > 2 and token not in STOPWORDS
    ]


def bm25_scores(query: str, documents: list[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    """Small dependency-free BM25 ranker for the retrieved result set."""
    query_terms = set(tokenize(query))
    tokenized = [tokenize(document) for document in documents]
    if not query_terms or not tokenized:
        return [0.0] * len(documents)

    document_frequency = Counter(
        term for term in query_terms
        for document in tokenized if term in set(document)
    )
    average_length = sum(map(len, tokenized)) / len(tokenized) or 1.0
    scores = []
    for document in tokenized:
        frequencies = Counter(document)
        score = 0.0
        for term in query_terms:
            frequency = frequencies[term]
            if not frequency:
                continue
            inverse_frequency = math.log(
                1 + (len(tokenized) - document_frequency[term] + 0.5)
                / (document_frequency[term] + 0.5)
            )
            denominator = frequency + k1 * (1 - b + b * len(document) / average_length)
            score += inverse_frequency * frequency * (k1 + 1) / denominator
        scores.append(score)
    return scores


def search_strategy(question: str) -> dict:
    cleaned = re.sub(r"\s+", " ", question).strip()
    terms = list(dict.fromkeys(tokenize(cleaned)))
    phrase = f'"{cleaned}"'
    alternatives = [
        cleaned,
        " AND ".join(terms[:6]) if terms else cleaned,
    ]
    return {
        "question": cleaned,
        "keywords": terms[:12],
        "queries": list(dict.fromkeys(alternatives)),
        "pubmed_query": f"({phrase}) OR ({' AND '.join(terms[:6])})" if terms else phrase,
        "note": "Search expansion is lexical and derived from your wording; review it before drawing conclusions.",
    }


def abstract_sentences(abstract: str) -> list[str]:
    return [
        sentence.strip()
        for sentence in re.split(r"(?<=[.!?])\s+", abstract or "")
        if len(sentence.strip()) > 35
    ]
