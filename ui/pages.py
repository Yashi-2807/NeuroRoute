"""NeuroRoute product pages: playground, analytics, request history, benchmarks."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ui.data import (
    database_is_available,
    load_benchmark_experiments,
    load_benchmark_results,
    load_complexity_summary,
    load_provider_summary,
    load_request_history,
    load_request_summary,
)
from ui.logic import execution_label, success_percentage


def _render_db_status() -> None:
    available, detail = database_is_available()
    if available:
        st.sidebar.success("MySQL connected")
    else:
        st.sidebar.warning("MySQL unavailable")
        st.sidebar.caption(detail)


def _format_ms(value) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):,.0f} ms"


def render_playground() -> None:
    from engine.orchestrator import route_verify_and_execute

    st.title("AI Playground")
    st.caption("Submit a request and inspect how NeuroRoute selects, executes and verifies an AI pathway.")

    st.info(
        "Privacy notice: NeuroRoute may send eligible prompts to Google Gemini, including when a local or cloud provider fails and fallback is used. "
        "Do not submit passwords, personal data, confidential company information or other sensitive content."
    )
    cloud_consent = st.checkbox(
        "I understand that this request may be processed by Google Gemini cloud services.",
        value=False,
        key="cloud_processing_consent",
    )
    allow_quality_escalation = st.checkbox(
        "Allow one additional cloud-model attempt if response verification requests escalation.",
        value=False,
        disabled=not cloud_consent,
        key="quality_escalation_consent",
    )

    with st.form("neuroroute_prompt_form", clear_on_submit=False):
        prompt = st.text_area(
            "Your request",
            placeholder="Example: Design a resilient model-routing strategy for a customer-support platform...",
            height=150,
            max_chars=12000,
        )
        submitted = st.form_submit_button(
            "Run NeuroRoute",
            type="primary",
            disabled=not cloud_consent,
            width="stretch",
        )

    if not cloud_consent:
        st.caption("Enable cloud-processing consent to run the hybrid router. This prototype can route requests to local or cloud models.")

    if submitted:
        clean_prompt = (prompt or "").strip()
        if not clean_prompt:
            st.warning("Enter a request before running NeuroRoute.")
            return
        progress_status = st.status(
            "Starting NeuroRoute execution...",
            state="running",
            expanded=True,
        )

        event_labels = {
            "execution_started": "Starting execution",
            "routing_started": "Analysing request complexity",
            "route_selected": "Route selected",
            "provider_attempt_started": "Executing provider",
            "provider_attempt_finished": "Provider attempt finished",
            "fallback_started": "Trying fallback provider",
            "verification_started": "Verifying response",
            "verification_finished": "Initial verification finished",
            "escalation_started": "Escalating to a higher-tier model",
            "escalation_finished": "Escalation attempt finished",
            "escalated_verification_started": "Verifying escalated response",
            "escalated_verification_finished": "Escalated verification finished",
            "telemetry_started": "Saving execution telemetry",
            "telemetry_finished": "Telemetry operation finished",
            "execution_finished": "Execution completed",
        }

        def report_progress(event, details):
            label = event_labels.get(event, event.replace("_", " ").title())

            progress_status.write(label)

            if details.get("provider"):
                progress_status.write(
                    f"Provider: {details['provider']}"
                )

            if details.get("model"):
                progress_status.write(
                    f"Model: {details['model']}"
                )

            if event == "route_selected":
                progress_status.write(
                    f"Complexity: {details['complexity']} "
                    f"({details['score']}/100)"
                )

            if event == "verification_finished":
                progress_status.write(
                    f"Verification: {details['status']} "
                    f"({details['score']}/100)"
                )

            if event == "telemetry_finished":
                progress_status.write(
                    "Database save: "
                    + ("Successful" if details["saved"] else "Unsuccessful")
                )

            if event == "execution_finished":
                progress_status.update(
                    label="NeuroRoute execution completed",
                    state="complete",
                    expanded=True,
                )

        try:
            plan, result, verification = route_verify_and_execute(
                clean_prompt,
                allow_cloud_escalation=allow_quality_escalation,
                persist_telemetry=True,
                progress_callback=report_progress,
            )
        except Exception as exc:
            progress_status.update(
                label="NeuroRoute execution failed",
                state="error",
                expanded=True,
            )
            st.error(
                f"NeuroRoute execution failed: {type(exc).__name__}: {exc}"
            )
            return

        st.divider()
        st.subheader("Execution result")
        status_label = execution_label(plan, result)
        if not result.success:
            st.error("The request could not be completed by the configured providers.")
        elif status_label == "Fallback / degraded route":
            st.warning(
                f"A fallback model handled this request. Requested model: {plan.model}; "
                f"executed model: {result.model}. Review the answer carefully, especially for high-complexity requests."
            )
        else:
            st.success("Request completed using the selected model.")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Complexity", f"{plan.complexity.title()} · {plan.score}/100")
        col2.metric("Selected model", plan.model)
        col3.metric("Executed model", result.model)
        col4.metric("Latency", _format_ms(result.total_latency_ms or result.latency_ms))

        st.markdown("#### Routing explanation")
        st.write(plan.reason)
        st.caption(f"Execution status: {status_label} · Provider: {result.provider} · Fallback used: {'Yes' if result.fallback_used else 'No'}")

        st.markdown("#### Response verification")
        v1, v2, v3 = st.columns(3)
        v1.metric("Verification status", verification.status)
        v2.metric("Heuristic score", f"{verification.score}/100")
        v3.metric("Factuality", "Not independently verified")
        if verification.reasons:
            for reason in verification.reasons:
                st.caption(f"• {reason}")
        st.caption("Verification is a heuristic quality check. PASS does not establish factual correctness.")

        st.markdown("#### AI response")
        if result.success and result.text:
            st.markdown(result.text)
        else:
            st.error(result.error or "No response was returned.")

        with st.expander("Execution trace and telemetry"):
            trace = getattr(result, "execution_attempts", []) or []
            if trace:
                st.dataframe(pd.DataFrame(trace), hide_index=True, width="stretch")
            st.write({
                "request_id": getattr(result, "request_id", None),
                "telemetry_saved": getattr(result, "telemetry_saved", False),
                "telemetry_error": getattr(result, "telemetry_error", None),
                "quality_escalated": getattr(result, "quality_escalated", False),
                "escalation_error": getattr(result, "escalation_error", None),
            })
        if getattr(result, "telemetry_saved", False):
            st.caption(f"Execution metadata saved to MySQL. Request ID: {result.request_id}")
        elif getattr(result, "telemetry_error", None):
            st.warning(f"Response completed, but telemetry could not be saved: {result.telemetry_error}")

    _render_db_status()


def render_analytics() -> None:
    st.title("System analytics")
    st.caption("Operational metrics from recorded NeuroRoute requests. These describe this local prototype's observed usage.")
    try:
        summary = load_request_summary()
        providers = load_provider_summary()
        complexity = load_complexity_summary()
    except Exception as exc:
        st.error(f"Could not load analytics from MySQL: {type(exc).__name__}: {exc}")
        return

    if summary.empty:
        st.info("No request telemetry is available yet. Run a request in the AI Playground first.")
        return

    row = summary.iloc[0]
    total = int(row["total_requests"] or 0)
    successful = int(row["successful_requests"] or 0)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total requests", f"{total:,}")
    c2.metric("Successful requests", f"{successful:,}")
    c3.metric("Success rate", f"{success_percentage(successful, total):.1f}%")
    c4.metric("Average latency", _format_ms(row["avg_latency_ms"]))

    left, right = st.columns(2)
    with left:
        st.subheader("Requests by provider")
        if not providers.empty:
            st.bar_chart(providers.set_index("provider")[["requests"]], width="stretch")
            st.dataframe(providers, hide_index=True, width="stretch")
        else:
            st.info("No provider usage recorded yet.")
    with right:
        st.subheader("Performance by complexity")
        if not complexity.empty:
            chart = complexity.set_index("complexity")[["avg_latency_ms"]].dropna()
            if not chart.empty:
                st.bar_chart(chart, width="stretch")
            st.dataframe(complexity, hide_index=True, width="stretch")
        else:
            st.info("No complexity records available.")
    st.caption("Historical records may include early development/test runs. Use benchmark experiments for controlled model comparisons.")
    _render_db_status()


def render_history() -> None:
    st.title("Request history")
    st.caption("Recent routing and verification metadata. Raw prompts and generated answers are not stored in this history view.")
    limit = st.selectbox("Records to show", [25, 50, 100, 250, 500], index=2)
    try:
        frame = load_request_history(limit)
    except Exception as exc:
        st.error(f"Could not load request history: {type(exc).__name__}: {exc}")
        return
    if frame.empty:
        st.info("No requests have been recorded yet.")
        return
    st.dataframe(frame, hide_index=True, width="stretch")
    st.download_button(
        "Download visible history as CSV",
        data=frame.to_csv(index=False).encode("utf-8"),
        file_name="neuroroute_request_history.csv",
        mime="text/csv",
    )
    _render_db_status()


def render_benchmark() -> None:
    st.title("Benchmark centre")
    st.caption("Review saved fixed-versus-adaptive experiments. Small pilots are exploratory, not statistically conclusive.")
    try:
        experiments = load_benchmark_experiments()
    except Exception as exc:
        st.error(f"Could not load benchmark experiments: {type(exc).__name__}: {exc}")
        st.info("Confirm that benchmark tables are initialized with: python -m benchmark.init_db")
        return
    if experiments.empty:
        st.info("No benchmark experiments found. Run a pilot with: python -m benchmark.runner --limit 3 --repeats 1 --seed 42 --retries 1")
        return

    labels = {
        row["experiment_id"]: f"{row['started_at']} · {row['dataset_version']} · {row['experiment_id'][:8]}"
        for _, row in experiments.iterrows()
    }
    selected_id = st.selectbox(
        "Experiment",
        options=list(labels),
        format_func=lambda key: labels[key],
    )
    meta = experiments.loc[experiments["experiment_id"] == selected_id].iloc[0]
    st.caption(f"Dataset: {meta['dataset_version']} · Repeats: {meta['repeats']} · Baseline: {meta['baseline_model']} · Pricing: {meta['pricing_version']}")
    try:
        results = load_benchmark_results(selected_id)
    except Exception as exc:
        st.error(f"Could not load benchmark results: {type(exc).__name__}: {exc}")
        return
    if results.empty:
        st.info("This experiment has no saved result rows.")
        return

    summary_rows = []
    for strategy, group in results.groupby("strategy"):
        total = len(group)
        successes = int(group["success"].astype(bool).sum())
        successful = group[group["success"].astype(bool)]
        costs = pd.to_numeric(group["estimated_cost_usd"], errors="coerce")
        summary_rows.append({
            "strategy": strategy,
            "requests": total,
            "success_rate_pct": success_percentage(successes, total),
            "median_success_latency_ms": round(float(successful["latency_ms"].median()), 2) if not successful.empty else None,
            "known_cloud_cost_usd": round(float(costs.sum()), 8) if costs.notna().any() else None,
            "fallback_requests": int(group["fallback_used"].astype(bool).sum()),
        })
    summary_frame = pd.DataFrame(summary_rows)
    st.subheader("Strategy comparison")
    st.dataframe(summary_frame, hide_index=True, width="stretch")
    st.subheader("Individual benchmark runs")
    display_columns = [
        "case_id", "expected_complexity", "strategy", "selected_model", "final_model",
        "success", "latency_ms", "input_tokens", "output_tokens", "estimated_cost_usd",
        "rubric_coverage", "verification_status", "fallback_used", "attempt_count", "error_type",
    ]
    st.dataframe(results[display_columns], hide_index=True, width="stretch")
    st.download_button(
        "Download experiment results as CSV",
        data=results.to_csv(index=False).encode("utf-8"),
        file_name=f"neuroroute_benchmark_{selected_id[:8]}.csv",
        mime="text/csv",
    )
    st.warning(
        "Rubric coverage is keyword-based, not factuality verification. Compare answer quality only for paired cases where both strategies succeeded. "
        "A missing local-compute estimate is not zero cost."
    )
    _render_db_status()
