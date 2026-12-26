from backend.utils.text_processing import search_strategy


def decompose_question(question: str) -> dict:
    strategy = search_strategy(question)
    return {
        **strategy,
        "focus": question.strip(),
        "disease": "Not separately identified; review the query terms.",
        "treatment_or_exposure": "Not separately identified; review the query terms.",
        "population": "Not separately identified; review the query terms.",
        "outcomes": "Not separately identified; review the query terms.",
        "agent": "Lexical question planner",
    }
