from functools import lru_cache

from backend.config import NLI_MODEL


@lru_cache(maxsize=1)
def _load_pipeline():
    if not NLI_MODEL:
        raise RuntimeError(
            "NLI is not configured. Set MEDISCOPE_NLI_MODEL to a locally available "
            "DeBERTa MNLI model and install the optional transformers and torch packages."
        )
    try:
        from transformers import pipeline
    except ImportError as exc:
        raise RuntimeError(
            "NLI requires optional packages. Install them with: pip install transformers torch"
        ) from exc
    return pipeline(
        "text-classification",
        model=NLI_MODEL,
        tokenizer=NLI_MODEL,
        local_files_only=True,
        top_k=None,
    )


def validate_pair(premise: str, hypothesis: str) -> dict:
    classifier = _load_pipeline()
    predictions = classifier({"text": premise, "text_pair": hypothesis}, truncation=True)
    scores = predictions[0] if predictions and isinstance(predictions[0], list) else predictions
    probabilities = {item["label"].lower(): float(item["score"]) for item in scores}
    label = max(probabilities, key=probabilities.get)
    return {
        "label": label,
        "probabilities": probabilities,
        "model": NLI_MODEL,
        "caution": "Model output is an automated text-pair classification, not clinical certainty.",
    }
