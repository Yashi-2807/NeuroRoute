# NeuroRoute — Self-Optimizing AI Inference Architecture

NeuroRoute is an adaptive AI inference system that intelligently selects an execution path for user requests based on their complexity and task requirements.

Instead of relying on a single AI model for every request, NeuroRoute combines local and cloud-based language models with deterministic tools to provide flexible and efficient request handling.

## Key Features

- **Adaptive Routing:** Selects suitable execution paths based on request complexity.
- **Task-Aware Planning:** Identifies task requirements and determines the appropriate model or tool.
- **Multi-Model Integration:** Supports local Ollama and cloud-based Google Gemini models.
- **Tool Execution:** Uses deterministic Python-based calculation for supported tasks.
- **Response Verification:** Applies heuristic checks to generated responses.
- **Fallback Mechanism:** Supports alternative execution paths when a model or service encounters errors.
- **Request History:** Maintains records of processed requests.
- **Analytics Dashboard:** Tracks request metrics, latency and estimated cloud costs.
- **Benchmark Centre:** Supports comparisons between adaptive routing and fixed-model execution.

## System Architecture

NeuroRoute follows a modular architecture consisting of:

1. **Request Analysis:** Evaluates incoming requests using a rule-based complexity estimator.
2. **Routing Engine:** Selects an appropriate execution pathway.
3. **Graph Planner:** Plans the model and tool execution flow.
4. **Orchestrator:** Coordinates the selected execution components.
5. **Model and Tool Execution:** Processes requests using local models, cloud models or deterministic tools.
6. **Mediator:** Supports fallback and alternative execution pathways.
7. **Response Verification:** Performs heuristic checks on generated responses.
8. **Database:** Stores request information for history and analytics.

```markdown
### Architecture Diagram

```mermaid
flowchart TD
    A["User Request"] --> B["Streamlit Interface"]
    B --> C["Complexity Estimator"]
    C --> D["Routing Engine"]
    D --> E["Graph Planner"]
    E --> F["Orchestrator"]

    F --> G["Local Model - Ollama"]
    F --> H["Cloud Model - Gemini"]
    F --> I["Tool Executor - Calculator"]

    G --> J["Mediator"]
    H --> J
    I --> J

    J --> K["Response Verifier"]
    K --> L["Final Response"]

    F --> M[("MySQL Database")]
    M --> N["History and Analytics"]
```


## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | User interface |
| Google Gemini API | Cloud-based AI inference |
| Ollama | Local model execution |
| Qwen 3.5 4B | Local language model |
| MySQL | Request and analytics storage |

## AI Approach

The current system uses rule-based complexity estimation and task-aware routing to select between available models and tools.

It integrates:
- Local and cloud language models
- Rule-based request classification
- Task-aware execution planning
- Python AST-based deterministic calculation
- Heuristic response verification
- Fallback and escalation mechanisms

The current routing mechanism is rule-based; trained machine learning-based routing and feedback-driven self-optimization are part of future development.

## Application Modules

- **AI Playground:** Interactive interface for submitting requests.
- **Analytics:** Displays request-related performance and usage metrics.
- **Request History:** Provides access to previously processed requests.
- **Benchmark Centre:** Facilitates model and routing comparisons.

## Future Scope

- Learning-based adaptive routing
- Feedback-driven optimization
- Retrieval-Augmented Generation (RAG)
- Support for additional AI models and tools
- Advanced performance and resource optimization