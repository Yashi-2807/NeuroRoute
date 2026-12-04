from models.model_result import ModelResult
from engine.verifier import verify_response


def make_result(text: str, success: bool = True) -> ModelResult:
    return ModelResult(provider="test", model="test-model", text=text, success=success)


def test_relevant_substantive_response_passes_basic_checks():
    result = make_result(
        "Python is a programming language used for automation, web development, "
        "data analysis and artificial intelligence. It is known for readable syntax."
    )
    verified = verify_response("What is Python?", result)
    assert verified.status == "PASS"
    assert verified.checks["topic_overlap"] is True


def test_empty_response_is_rejected():
    verified = verify_response("Explain Python", make_result(""))
    assert verified.status == "REJECTED"
    assert verified.score == 0


def test_off_topic_response_needs_review():
    result = make_result(
        "Bananas grow in warm tropical climates and are harvested throughout the year. "
        "They are used in cooking, desserts, smoothies and many other foods."
    )
    verified = verify_response("Explain Python programming", result)
    assert verified.status in {"NEEDS_REVIEW", "REJECTED"}
    assert verified.checks["topic_overlap"] is False


def test_placeholder_is_flagged():
    result = make_result(
        "Python is a programming language used for software development and automation. "
        "TODO: add more information here."
    )
    verified = verify_response("What is Python?", result)
    assert verified.checks["no_placeholder_markers"] is False
    assert verified.status != "PASS"


def test_verifier_does_not_claim_factual_verification():
    verified = verify_response(
        "What is Python?",
        make_result("Python is a programming language used for automation and data analysis.")
    )
    assert any("factual" in item.lower() for item in verified.limitations)
