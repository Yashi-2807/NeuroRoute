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
    st.caption(
        "Submit a request and let NeuroRoute select, execute and verify "
        "an appropriate AI pathway."
    )

    st.info(
        "Privacy notice: Requests may be processed by Google Gemini cloud "
        "services depending on routing and fallback decisions. Avoid entering "
        "passwords, personal information or confidential content."
    )

    with st.form("neuroroute_prompt_form", clear_on_submit=False):
        prompt = st.text_area(
            "Your question",
            placeholder="Example: Design a reliable AI inference architecture...",
            height=140,
            max_chars=12000,
        )
        submitted = st.form_submit_button(
            "Run NeuroRoute",
            type="primary",
            width="stretch",
        )

    if submitted:
        clean_prompt = (prompt or "").strip()

        if not clean_prompt:
            st.warning("Enter a question before running NeuroRoute.")
            return

        progress_status = st.status(
            "NeuroRoute is processing your request...",
            state="running",
            expanded=False,
        )

        event_labels = {
            "execution_started": "Starting request processing",
            "routing_started": "Analysing request complexity",
            "route_selected": "Inference pathway selected",
            "provider_attempt_started": "Running selected model",
            "provider_attempt_finished": "Model response received",
            "fallback_started": "Trying an alternative model",
            "verification_started": "Checking response quality",
            "verification_finished": "Response quality check completed",
            "escalation_started": "Attempting quality improvement",
            "escalation_finished": "Quality improvement attempt completed",
            "escalated_verification_started": "Checking improved response",
            "escalated_verification_finished": "Final quality check completed",
            "telemetry_started": "Recording performance metrics",
            "telemetry_finished": "Performance metrics recorded",
            "execution_finished": "Request completed",
        }

        def report_progress(event, details):
            label = event_labels.get(
                event, "Processing your request"
            )
            progress_status.write(label)

            if event == "execution_finished":
                progress_status.update(
                    label="NeuroRoute execution completed",
                    state="complete",
                    expanded=False,
                )

        try:
            plan, result, verification = route_verify_and_execute(
                clean_prompt,
                allow_cloud_escalation=False,
                persist_telemetry=True,
                progress_callback=report_progress,
            )
        except Exception as exc:
            progress_status.update(
                label="Request processing failed",
                state="error",
                expanded=False,
            )
            st.error(
                f"NeuroRoute encountered an error: {type(exc).__name__}: {exc}"
            )
            return

        st.divider()
        st.subheader("Execution result")

        status_label = execution_label(plan, result)

        if not result.success:
            st.error(
                "The request could not be completed by the configured models."
            )
        elif status_label == "Fallback / degraded route":
            st.warning(
                "An alternative model completed the request. "
                "Review the response carefully."
            )
        else:
            st.success("Request completed.")

        # Collect execution metrics.
        attempts = getattr(result, "execution_attempts", []) or []
        latency = result.total_latency_ms or result.latency_ms
        input_tokens = getattr(result, "input_tokens", None)
        output_tokens = getattr(result, "output_tokens", None)

        # Display six metrics in a balanced 3-column layout.
        c1, c2, c3 = st.columns(3)
        c1.metric(
            "Complexity",
            f"{plan.complexity.title()} · {plan.score}/100",
        )
        c2.metric("Selected model", plan.model)
        c3.metric("Executed model", result.model)

        c4, c5, c6 = st.columns(3)
        c4.metric("Total latency", _format_ms(latency))
        c5.metric(
            "Input tokens",
            f"{input_tokens:,}" if input_tokens is not None else "Unavailable",
        )
        c6.metric(
            "Output tokens",
            f"{output_tokens:,}" if output_tokens is not None else "Unavailable",
        )

        st.divider()
        st.subheader("Answer")

        if result.success and result.text:
            st.markdown(result.text)
        else:
            st.error(result.error or "No response was returned.")

        # One expandable section for technical and diagnostic information.
        with st.expander("Additional Information", expanded=False):
            st.markdown("#### Routing decision")
            st.write(plan.reason or "No additional routing explanation available.")

            st.caption(
                f"Execution status: {status_label} · "
                f"Provider: {result.provider} · "
                f"Fallback used: {'Yes' if result.fallback_used else 'No'}"
            )

            st.divider()
            st.markdown("#### Response quality")

            v1, v2 = st.columns(2)
            v1.metric("Verification status", verification.status)
            v2.metric("Heuristic quality score", f"{verification.score}/100")

            if verification.reasons:
                for reason in verification.reasons:
                    st.caption(f"• {reason}")

            st.caption(
                "This is a heuristic quality check, not independent "
                "fact-checking. PASS does not guarantee factual correctness."
            )

            st.divider()
            st.markdown("#### Planned capabilities")

            graph = getattr(result, "execution_graph", {}) or {}
            capabilities = graph.get("capabilities", [])

            if capabilities:
                st.write(", ".join(capabilities))
            else:
                st.caption("No additional capabilities were selected.")

            if graph:
                st.caption(
                    f"Risk assessment: {str(graph.get('risk', 'Unavailable')).title()}"
                )

            st.divider()
            st.markdown("#### Model execution history")

            if attempts:
                history_rows = []

                for attempt in attempts:
                    attempt_cost = attempt.get("estimated_cost_usd")
                    if attempt.get("provider") == "ollama":
                        attempt_cost_display = "Local · not measured"
                    elif attempt_cost is not None:
                        attempt_cost_display = f"${float(attempt_cost):.6f}"
                    else:
                        attempt_cost_display = "Unavailable"

                    history_rows.append({
                        "Model": attempt.get("model", "Unavailable"),
                        "Status": (
                            "Completed" if attempt.get("success") else "Failed"
                        ),
                        "Latency": _format_ms(attempt.get("latency_ms")),
                        "Estimated cost": attempt_cost_display,
                    })

                st.dataframe(
                    pd.DataFrame(history_rows),
                    hide_index=True,
                    width="stretch",
                )
            else:
                st.caption("No model-attempt history is available.")

            st.divider()
            st.markdown("#### Execution record")

            if getattr(result, "telemetry_saved", False):
                st.success("Performance metadata saved successfully.")
            elif getattr(result, "telemetry_error", None):
                st.warning("Performance metadata could not be saved.")
            else:
                st.caption("No saved execution record is available.")

            st.caption(
                "Additional quality escalation: "
                + (
                    "Used"
                    if getattr(result, "quality_escalated", False)
                    else "Not used"
                )
            )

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
