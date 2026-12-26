from backend.agents.extraction_agent import extract_many
from backend.agents.research_gap_agent import identify_gaps
from backend.utils.citation_utils import citation


def generate_report(question: str, search_strategy: dict, papers: list[dict]) -> str:
    lines = [
        "# MEDI-SCOPE AI — Evidence Brief",
        "",
        "> This brief summarizes indexed metadata and abstracts; it is not medical advice. "
        "Automated extraction can miss context. Verify each source before use.",
        "",
        "## Research question",
        question,
        "",
        "## Search strategy",
        f"- PubMed query: `{search_strategy.get('pubmed_query', question)}`",
        f"- Derived keywords: {', '.join(search_strategy.get('keywords', [])) or 'None'}",
        f"- Unique records retrieved: {len(papers)}",
        "",
        "## Evidence from selected records",
    ]
    for index, paper in enumerate(papers, 1):
        link = paper.get("url", "")
        title = paper.get("title") or "Title not reported"
        label = f"[{title}]({link})" if link else title
        evidence = extract_many([paper])[0]
        lines.extend([
            "",
            f"### {index}. {label}",
            f"- Citation: {citation(paper)}",
            f"- Abstract finding: {evidence['main_findings']}",
            f"- Study design: {evidence['study_design']}",
            f"- Sample size: {evidence['sample_size']}",
        ])
    gap = identify_gaps(papers)
    lines.extend([
        "",
        "## Potential search leads",
        gap["explanation"],
        "",
        ", ".join(item["topic"] for item in gap["candidate_topics"]) or "No single-record terms identified.",
        "",
        "## Evidence confidence and limitations",
        "- This is an abstract-level evidence map, not a systematic review or formal risk-of-bias assessment.",
        "- Search coverage depends on the query and the returned records; absence from these results is not proof of absence.",
        "- No clinical certainty, causal conclusion, or model-generated contradiction claim is made.",
        "",
        "## References",
    ])
    lines.extend(f"{index}. {citation(paper)}" for index, paper in enumerate(papers, 1))
    return "\n".join(lines)
