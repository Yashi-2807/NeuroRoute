# NeuroRoute database telemetry

NeuroRoute writes one summary row to `request_logs` and one row per provider
execution attempt to `model_runs` after `route_verify_and_execute()` completes.

## Privacy defaults

- Raw prompts and generated answers are not persisted.
- The request table stores a SHA-256 prompt digest and character length only.
- Model-run records store provider/model names, success, latency, token counts,
  optional cost estimates, and an error type (not the full error message).
- Database logging is best-effort. A database outage is reported on the result
  and does not discard a successful model response.
- Cloud escalation remains opt-in because it may send prompt content to a cloud API.

## Important interpretation

`verification_status` and `verification_score` represent the current automated
heuristic checks. They are not proof of factual accuracy. `estimated_cost_usd`
remains NULL until provider pricing is configured and validated for the exact
model, region, and billing tier.

## Run a logged request

```bash
python -c "from engine.orchestrator import route_verify_and_execute; p,r,v=route_verify_and_execute('What is Python?'); print(r.telemetry_saved, r.request_id, r.telemetry_error)"
```

Inspect stored records in MySQL:

```sql
SELECT request_id, complexity, selected_provider, final_provider,
       success, total_latency_ms, verification_status
FROM request_logs ORDER BY created_at DESC LIMIT 10;

SELECT request_id, attempt_number, provider, model, success, latency_ms,
       input_tokens, output_tokens, error_type
FROM model_runs ORDER BY run_id DESC LIMIT 20;
```
