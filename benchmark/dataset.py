"""Versioned synthetic benchmark set for model-routing experiments.

Rubric groups measure reference-keyword coverage only. They are not factuality
or overall answer-quality scores. Dataset v1.1 adds cases across three tiers.
"""

DATASET_VERSION = "v1.1"

CASES = [
    {
        "case_id": "low_python_definition", "complexity": "low",
        "prompt": "In two short sentences, what is Python?",
        "rubric_groups": [["programming language"], ["readable syntax", "easy to read", "readability"]],
    },
    {
        "case_id": "medium_rag_explanation", "complexity": "medium",
        "prompt": "Explain how retrieval-augmented generation (RAG) works and give one practical example.",
        "rubric_groups": [["retrieval"], ["augmented"], ["generation"], ["knowledge base", "documents", "external data"], ["large language model", "llm"]],
    },
    {
        "case_id": "high_routing_architecture", "complexity": "high",
        "prompt": "Design an enterprise AI inference router that chooses between local and cloud models. Explain complexity assessment, fallback handling, privacy controls, and how to benchmark latency, cost, and response quality.",
        "rubric_groups": [["complexity", "difficulty"], ["local model", "local inference"], ["cloud model", "cloud provider"], ["fallback", "retry"], ["privacy", "sensitive data"], ["latency"], ["cost"], ["quality", "accuracy", "evaluation"]],
    },
    {
        "case_id": "low_email_rewrite", "complexity": "low",
        "prompt": "Rewrite this sentence politely: Send me the report today.",
        "rubric_groups": [["please"], ["report"], ["today"]],
    },
    {
        "case_id": "medium_sql_index", "complexity": "medium",
        "prompt": "Explain what a database index does, why it can speed up SELECT queries, and give one example of when an index may not help.",
        "rubric_groups": [["index"], ["search", "lookup", "find"], ["select", "query"], ["write", "insert", "update"], ["example"]],
    },
    {
        "case_id": "high_failure_recovery", "complexity": "high",
        "prompt": "Design a failure-recovery plan for an AI service that depends on two model providers. Compare timeout handling, bounded retries with exponential backoff, circuit breakers, fallback models, and user-visible degradation. Include risks and monitoring metrics.",
        "rubric_groups": [["timeout"], ["exponential backoff", "backoff"], ["circuit breaker"], ["fallback"], ["monitor", "metrics"], ["degradation", "graceful"], ["risk", "trade-off"]],
    },
    {
        "case_id": "low_bullet_summary", "complexity": "low",
        "prompt": "Give three practical benefits of using version control in a software project.",
        "rubric_groups": [["history", "changes"], ["collaboration", "team"], ["revert", "rollback", "restore"]],
    },
    {
        "case_id": "medium_local_cloud_tradeoffs", "complexity": "medium",
        "prompt": "Explain two advantages and two limitations of running an open language model locally instead of calling a hosted AI API.",
        "rubric_groups": [["privacy", "data control"], ["offline", "internet"], ["hardware", "memory", "gpu"], ["maintenance", "updates", "latency"]],
    },
    {
        "case_id": "high_model_selection_policy", "complexity": "high",
        "prompt": "Develop a model-selection policy for a customer-support platform handling simple FAQs, technical troubleshooting, and sensitive account requests. Specify routing signals, privacy constraints, escalation rules, cost controls, and evaluation metrics.",
        "rubric_groups": [["routing", "route"], ["complexity", "intent"], ["privacy", "sensitive"], ["escalation", "fallback"], ["cost", "budget"], ["evaluation", "metric"], ["customer", "support"]],
    },
]
