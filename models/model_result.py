"""Provider-neutral response and execution metadata."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class ModelResult:
    """Common result format returned by local and cloud model adapters."""

    provider: str
    model: str
    text: str = ""
    latency_ms: float = 0.0
    success: bool = True
    input_tokens: int | None = None
    output_tokens: int | None = None
    # None means pricing/computation estimates have not been calculated.
    estimated_cost_usd: float | None = None
    error: str | None = None
    initial_route: str | None = None
    route_reason: str | None = None
    complexity: str | None = None
    complexity_score: int | None = None
    fallback_used: bool = False
    # Verification is a set of automated checks, not proof of factual truth.
    verification_status: str | None = None
    verification_score: int | None = None
    verification_reasons: list[str] = field(default_factory=list)
    factuality_verified: bool = False
    # Quality escalation is opt-in because it can send a local prompt to cloud AI.
    escalation_attempted: bool = False
    quality_escalated: bool = False
    escalation_model: str | None = None
    escalation_error: str | None = None
    # Every provider attempt, including unsuccessful fallbacks, for telemetry.
    execution_attempts: list[dict[str, Any]] = field(default_factory=list)
    total_latency_ms: float | None = None
    request_id: str | None = None
    telemetry_saved: bool = False
    telemetry_error: str | None = None

    # Dynamic inference graph and deterministic tool execution metadata.
    execution_graph: dict[str, Any] = field(default_factory=dict)
    tool_results: list[dict[str, Any]] = field(default_factory=list)
    graph_execution_trace: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Return a JSON-friendly dictionary for logs and dashboards."""
        return asdict(self)
