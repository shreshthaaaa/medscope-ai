def citation(paper: dict) -> str:
    authors = paper.get("authors") or []
    first_author = authors[0] if authors else "Author not reported"
    if len(authors) > 1:
        first_author += " et al."
    year = (paper.get("publication_date") or "Date not reported")[:4]
    title = paper.get("title") or "Title not reported"
    journal = paper.get("journal") or "Journal not reported"
    identifier = paper.get("doi") or paper.get("pmid") or "Identifier not reported"
    return f"{first_author} ({year}). {title}. {journal}. {identifier}."
