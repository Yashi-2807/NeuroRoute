"""Transparent, deterministic checks for AI response usability.

These checks assess basic relevance and response structure. They do NOT prove
factual correctness. Factual verification requires trusted evidence/sources.
"""

from dataclasses import asdict, dataclass
import re

from models.model_result import ModelResult


_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "could",
    "did", "do", "does", "for", "from", "give", "how", "i", "in", "into",
    "is", "it", "its", "me", "of", "on", "or", "please", "should", "show",
    "tell", "that", "the", "their", "them", "then", "there", "these", "this",
    "to", "use", "was", "what", "when", "where", "which", "who", "why",
    "will", "with", "would", "you", "your", "example", "explain",
}
_PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|FIXME|PLACEHOLDER|INSERT_HERE)\b|lorem ipsum|\[insert\b",
    re.IGNORECASE,
)
_TOKEN_RE = re.compile(r"[a-zA-Z0-9_+-]{2,}")


@dataclass(frozen=True)
class VerificationResult:
    """Auditable result from the basic response-quality checks."""

    status: str
    score: int
    checks: dict[str, bool]
    reasons: tuple[str, ...]
    limitations: tuple[str, ...] = (
        "These checks assess response usability, not factual truth.",
        "Factual verification requires trusted evidence, citations, or human review.",
    )

    def to_dict(self) -> dict:
        return asdict(self)


def _meaningful_tokens(text: str) -> set[str]:
    return {
        token.lower()
        for token in _TOKEN_RE.findall(text or "")
        if token.lower() not in _STOP_WORDS
    }


def verify_response(prompt: str, result: ModelResult) -> VerificationResult:
    """Check provider success, non-empty output, topic overlap and basic structure.

    PASS means the basic checks passed; it must never be presented as proof that
    the answer is factually correct.
    """
    answer = (result.text or "").strip()
    checks: dict[str, bool] = {
        "provider_success": bool(result.success),
        "non_empty_response": bool(answer),
    }
    reasons: list[str] = []

    if not result.success:
        reasons.append("The selected model/provider reported an execution failure.")
    if not answer:
        reasons.append("The model returned an empty response.")
    if not result.success or not answer:
        return VerificationResult(
            status="REJECTED", score=0, checks=checks, reasons=tuple(reasons)
        )

    answer_words = answer.split()
    prompt_terms = _meaningful_tokens(prompt)
    answer_terms = _meaningful_tokens(answer)

    if prompt_terms:
        overlap = len(prompt_terms & answer_terms) / len(prompt_terms)
        topic_relevance = overlap >= 0.15
        relevance_points = round(min(overlap, 1.0) * 40)
    else:
        # No meaningful terms to compare: do not pretend relevance was measured.
        overlap = None
        topic_relevance = False
        relevance_points = 0
        reasons.append("Topic overlap could not be evaluated for this prompt.")

    enough_substance = len(answer_words) >= 8
    if len(answer_words) >= 30:
        substance_points = 25
    elif len(answer_words) >= 15:
        substance_points = 20
    elif len(answer_words) >= 8:
        substance_points = 14
    else:
        substance_points = 5



    cleaned_answer = answer.rstrip()

    # Ignore closing Markdown formatting and math delimiters.
    cleaned_answer = re.sub(
        r"(?:\*{1,2}|_{1,2}|`{1,3}|\${1,2})+\s*$",
        "",
        cleaned_answer,
    ).rstrip()

    appears_complete = bool(
        re.search(r"[.!?;:]\s*$", cleaned_answer)
        or re.search(r"\d+(?:\.\d+)?\s*$", cleaned_answer)
        or answer.rstrip().endswith("```")
        or len(answer_words) >= 80
    )


    has_no_placeholders = _PLACEHOLDER_RE.search(answer) is None
    completion_points = 15 if appears_complete else 8
    placeholder_points = 20 if has_no_placeholders else 0

    checks.update({
        "topic_overlap": topic_relevance,
        "minimum_substance": enough_substance,
        "appears_complete": appears_complete,
        "no_placeholder_markers": has_no_placeholders,
    })

    if not topic_relevance:
        reasons.append("The response has weak lexical overlap with the request; semantic relevance needs review.")
    if not enough_substance:
        reasons.append("The response is very short and may be incomplete.")
    if not appears_complete:
        reasons.append("The response may end abruptly or lack a clear completion marker.")
    if not has_no_placeholders:
        reasons.append("The response contains a placeholder/TODO marker.")

    score = max(0, min(100, relevance_points + substance_points + completion_points + placeholder_points))

    if topic_relevance and enough_substance and appears_complete and has_no_placeholders and score >= 60:
        status = "PASS"
        if not reasons:
            reasons.append("All configured basic response-quality checks passed.")
    elif score >= 30:
        status = "NEEDS_REVIEW"
    else:
        status = "REJECTED"

    return VerificationResult(
        status=status,
        score=score,
        checks=checks,
        reasons=tuple(reasons),
    )
