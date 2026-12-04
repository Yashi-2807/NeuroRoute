# NeuroRoute response verification

## What this version checks

The first verifier is a transparent, deterministic baseline. It checks:

- whether the model call succeeded and returned non-empty text;
- lexical overlap between meaningful prompt terms and response terms;
- whether the response has a minimum amount of substance;
- whether the response appears to end cleanly;
- whether obvious TODO/placeholder markers remain.

It produces `PASS`, `NEEDS_REVIEW`, or `REJECTED` plus a 0-100 heuristic score and individual check results.

## Important limitation

`PASS` means only that the configured basic checks passed. It does **not** mean the answer is factually correct, safe, complete for every use case, or suitable for an important business decision. Lexical overlap is not semantic understanding. Factual verification needs trusted evidence, citations, domain-specific validators, or human review.

## Escalation and privacy

`route_verify_and_execute()` escalates at most once, from local Ollama to Gemini Flash-Lite or from Gemini Flash-Lite to the configured advanced Gemini model. It only escalates when the initial response does not pass the baseline checks.

Cloud escalation defaults to **disabled** (`allow_cloud_escalation=False`) because it can send a prompt that was initially processed locally to an external provider. A user interface should make this explicit and obtain the user's consent before enabling it.

## Interview explanation

"I implemented a deterministic response-quality baseline that checks provider success, non-empty output, topic-term overlap, minimum substance and obvious incomplete placeholders. The result is auditable and includes limitations. It is not presented as factual verification. When enabled by the user, the orchestrator can try one higher model tier and retain the answer with the stronger heuristic score."
