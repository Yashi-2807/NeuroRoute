
"""Dynamic inference graph generation from the AI Mediator's plan."""

from dataclasses import asdict, dataclass

from engine.mediator import MediatorPlan


@dataclass
class GraphNode:
    id: str
    action: str
    status: str
    reason: str


@dataclass
class ExecutionGraph:
    complexity: str
    complexity_score: int
    risk: str
    capabilities: list[str]
    max_model_calls: int
    nodes: list[GraphNode]
    edges: list[tuple[str, str]]

    def to_dict(self) -> dict:
        return {
            "complexity": self.complexity,
            "complexity_score": self.complexity_score,
            "risk": self.risk,
            "capabilities": self.capabilities,
            "max_model_calls": self.max_model_calls,
            "nodes": [asdict(node) for node in self.nodes],
            "edges": [
                {"from": source, "to": target}
                for source, target in self.edges
            ],
        }


def build_execution_graph(plan: MediatorPlan) -> ExecutionGraph:
    """Generate an execution graph using the mediator's decisions."""

    capabilities = list(plan.required_tools)

    nodes = [
        GraphNode(
            "input", "validate_input", "planned",
            "Receive and validate the user request.",
        ),
        GraphNode(
            "complexity", "analyse_request", "completed",
            f"Mediator estimated complexity as {plan.complexity} "
            f"({plan.complexity_score}/100).",
        ),
        GraphNode(
            "capabilities", "identify_requirements", "completed",
            f"Task type: {plan.task_type}.",
        ),
    ]

    edges = [
        ("input", "complexity"),
        ("complexity", "capabilities"),
    ]

    previous = "capabilities"

    for capability in capabilities:
        if capability == "calculator":
            action = "execute_calculator"
            status = "planned"
            reason = "Mediator selected the integrated deterministic calculator."
        elif capability == "retrieval":
            action = "retrieve_context"
            status = "planned_not_integrated"
            reason = "Retrieval capability identified but not integrated."
        elif capability == "vision":
            action = "process_image"
            status = "requires_image_input"
            reason = "Visual processing requires image input and an integrated vision model."
        elif capability == "audio":
            action = "process_audio"
            status = "requires_audio_input"
            reason = "Audio processing requires audio input and an integrated audio model."
        else:
            continue

        nodes.append(GraphNode(capability, action, status, reason))
        edges.append((previous, capability))
        previous = capability

    nodes.append(
        GraphNode(
            "inference", "execute_selected_model", "planned",
            f"Mediator selected {plan.selected_provider} / {plan.selected_model}.",
        )
    )
    edges.append((previous, "inference"))

    nodes.append(
        GraphNode(
            "verification", "verify_response", "planned",
            "Apply configured response verification checks.",
        )
    )
    edges.append(("inference", "verification"))

    if plan.risk == "high" or plan.complexity == "high":
        nodes.append(
            GraphNode(
                "escalation", "consider_escalation", "conditional",
                "Consider escalation if verification fails and permission is enabled.",
            )
        )
        edges.append(("verification", "escalation"))
        final_node = "escalation"
        max_model_calls = 3
    else:
        final_node = "verification"
        max_model_calls = 2

    nodes.append(
        GraphNode(
            "termination", "return_result", "planned",
            "Return the final response after execution and verification.",
        )
    )
    edges.append((final_node, "termination"))

    return ExecutionGraph(
        complexity=plan.complexity,
        complexity_score=plan.complexity_score,
        risk=plan.risk,
        capabilities=capabilities,
        max_model_calls=max_model_calls,
        nodes=nodes,
        edges=edges,
    )
