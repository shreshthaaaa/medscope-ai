import re

from backend.utils.text_processing import abstract_sentences


DESIGN_TERMS = (
    "randomized controlled trial", "randomised controlled trial", "cohort study",
    "case-control study", "cross-sectional study", "systematic review",
    "meta-analysis", "clinical trial", "case series", "observational study",
    "qualitative study",
)


def extract_evidence(paper: dict) -> dict:
    abstract = paper.get("abstract", "")
    sentences = abstract_sentences(abstract)
    findings = next(
        (sentence for sentence in reversed(sentences)
         if any(word in sentence.lower() for word in ("conclude", "suggest", "associated", "found", "result"))),
        sentences[-1] if sentences else "Not reported",
    )
    match = re.search(
        r"\b(?:n\s*=\s*|(?:enrolled|included|recruited|randomized|randomised)\s+)"
        r"([\d,]+)\s+(?:participants|patients|subjects|individuals|adults|children)?",
        abstract,
        flags=re.IGNORECASE,
    )
    design = next((term for term in DESIGN_TERMS if term in abstract.lower()), "Not reported")
    methods = next(
        (sentence for sentence in sentences if any(word in sentence.lower()
         for word in ("method", "random", "retrospective", "prospective", "trial", "cohort", "design"))),
        "Not reported",
    )
    limitations = next(
        (sentence for sentence in sentences if any(word in sentence.lower()
         for word in ("limitation", "limited by", "limitations include", "small sample"))),
        "Not reported",
    )
    return {
        "paper": paper,
        "objective": sentences[0] if sentences else "Not reported",
        "methodology": methods,
        "study_design": design,
        "sample_size": match.group(1).replace(",", "") if match else "Not reported",
        "population": "Not reported",
        "intervention_or_exposure": "Not reported",
        "outcomes": "Not reported",
        "main_findings": findings,
        "limitations": limitations,
        "extraction_note": "Fields are extracted from the indexed abstract only; missing details are not inferred.",
    }


def extract_many(papers: list[dict]) -> list[dict]:
    return [extract_evidence(paper) for paper in papers]
