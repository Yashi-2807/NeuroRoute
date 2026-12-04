"""Small, testable presentation helpers for the NeuroRoute UI."""


def execution_label(plan, result) -> str:
    """Describe whether the requested model ran or a fallback handled the request."""
    if not result.success:
        return "Failed"
    if result.model != plan.model:
        return "Fallback / degraded route"
    return "Selected model executed"


def success_percentage(success_count: int, total_count: int) -> float:
    """Return a safe success percentage; zero when there are no records."""
    if total_count <= 0:
        return 0.0
    return round((success_count / total_count) * 100.0, 2)
