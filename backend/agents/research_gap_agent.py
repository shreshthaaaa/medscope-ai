from backend.services.rag_service import topic_frequencies


def identify_gaps(papers: list[dict]) -> dict:
    topics = topic_frequencies(papers, limit=12)
    sparse = [topic for topic in topics if topic["paper_count"] == 1]
    return {
        "candidate_topics": sparse,
        "coverage": len(papers),
        "explanation": (
            "These terms occur in only one retrieved record in this search result set. "
            "They are leads for further searching, not claims that a topic is understudied overall."
        ),
        "method": "Frequency screening of title and abstract terms; BERTopic is not enabled.",
        "warning": "Coverage is limited to the databases, query, and result limit used for this search.",
    }
