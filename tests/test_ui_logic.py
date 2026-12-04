from types import SimpleNamespace

from ui.logic import execution_label, success_percentage


def test_execution_label_marks_fallback_model_as_degraded():
    plan = SimpleNamespace(model="gemini-3.8-flash")
    result = SimpleNamespace(success=True, model="qwen3.5:4b")
    assert execution_label(plan, result) == "Fallback / degraded route"


def test_execution_label_marks_selected_model():
    plan = SimpleNamespace(model="qwen3.5:4b")
    result = SimpleNamespace(success=True, model="qwen3.5:4b")
    assert execution_label(plan, result) == "Selected model executed"


def test_execution_label_marks_failed_request():
    plan = SimpleNamespace(model="qwen3.5:4b")
    result = SimpleNamespace(success=False, model="qwen3.5:4b")
    assert execution_label(plan, result) == "Failed"


def test_success_percentage_handles_empty_data():
    assert success_percentage(0, 0) == 0.0
    assert success_percentage(3, 4) == 75.0
