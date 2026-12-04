CREATE TABLE IF NOT EXISTS benchmark_experiments (
    experiment_id CHAR(36) NOT NULL PRIMARY KEY,
    dataset_version VARCHAR(32) NOT NULL,
    baseline_model VARCHAR(120) NOT NULL,
    repeats SMALLINT UNSIGNED NOT NULL DEFAULT 1,
    pricing_version VARCHAR(80) NOT NULL,
    random_seed INT NULL,
    started_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    completed_at DATETIME(6) NULL,
    INDEX idx_benchmark_started_at (started_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS benchmark_results (
    result_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    experiment_id CHAR(36) NOT NULL,
    case_id VARCHAR(80) NOT NULL,
    expected_complexity VARCHAR(16) NOT NULL,
    strategy VARCHAR(20) NOT NULL,
    selected_provider VARCHAR(40) NOT NULL,
    selected_model VARCHAR(120) NOT NULL,
    final_provider VARCHAR(40) NOT NULL,
    final_model VARCHAR(120) NOT NULL,
    success BOOLEAN NOT NULL DEFAULT FALSE,
    latency_ms DECIMAL(12,3) NULL,
    input_tokens INT UNSIGNED NULL,
    output_tokens INT UNSIGNED NULL,
    estimated_cost_usd DECIMAL(14,10) NULL,
    cost_basis VARCHAR(255) NOT NULL,
    verification_status VARCHAR(20) NULL,
    verification_score DECIMAL(5,2) NULL,
    rubric_coverage DECIMAL(5,2) NULL,
    fallback_used BOOLEAN NOT NULL DEFAULT FALSE,
    attempt_count SMALLINT UNSIGNED NOT NULL DEFAULT 1,
    error_type VARCHAR(120) NULL,
    attempt_details_json JSON NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_benchmark_results_experiment (experiment_id),
    INDEX idx_benchmark_results_strategy (strategy),
    INDEX idx_benchmark_results_case (case_id),
    CONSTRAINT fk_benchmark_result_experiment
        FOREIGN KEY (experiment_id) REFERENCES benchmark_experiments(experiment_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
