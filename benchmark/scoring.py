"""Repeatable reference-keyword coverage; not factual verification."""


def rubric_coverage(answer: str, rubric_groups: list[list[str]]) -> float | None:
    if not rubric_groups:
        return None
    text = (answer or "").casefold()
    if not text.strip():
        return 0.0
    matched = sum(any(term.casefold() in text for term in group) for group in rubric_groups)
    return round(100.0 * matched / len(rubric_groups), 2)
