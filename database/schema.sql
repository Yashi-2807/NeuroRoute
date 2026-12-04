-- NeuroRoute telemetry schema.
-- By design, raw prompts and generated answers are NOT stored in these tables.

CREATE TABLE IF NOT EXISTS request_logs (
    request_id CHAR(36) NOT NULL PRIMARY KEY,
    prompt_hash CHAR(64) NOT NULL,
    prompt_length INT UNSIGNED NOT NULL,
    complexity VARCHAR(16) NOT NULL,
    complexity_score SMALLINT UNSIGNED NOT NULL,
    selected_provider VARCHAR(40) NOT NULL,
    selected_model VARCHAR(120) NOT NULL,
    route_reason VARCHAR(500) NULL,
    final_provider VARCHAR(40) NULL,
    final_model VARCHAR(120) NULL,
    success BOOLEAN NOT NULL DEFAULT FALSE,
    fallback_used BOOLEAN NOT NULL DEFAULT FALSE,
    total_latency_ms DECIMAL(12,3) NULL,
    verification_status VARCHAR(20) NULL,
    verification_score DECIMAL(5,2) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_request_created_at (created_at),
    INDEX idx_request_complexity (complexity),
    INDEX idx_request_success (success)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE IF NOT EXISTS model_runs (
    run_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    request_id CHAR(36) NOT NULL,
    provider VARCHAR(40) NOT NULL,
    model VARCHAR(120) NOT NULL,
    attempt_number SMALLINT UNSIGNED NOT NULL DEFAULT 1,
    success BOOLEAN NOT NULL DEFAULT FALSE,
    latency_ms DECIMAL(12,3) NULL,
    input_tokens INT UNSIGNED NULL,
    output_tokens INT UNSIGNED NULL,
    estimated_cost_usd DECIMAL(14,8) NULL,
    error_type VARCHAR(120) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_model_runs_request (request_id),
    INDEX idx_model_runs_provider_model (provider, model),
    CONSTRAINT fk_model_runs_request
        FOREIGN KEY (request_id) REFERENCES request_logs(request_id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
