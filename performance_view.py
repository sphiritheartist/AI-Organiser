"""Streamlit interface for local model evaluations and report downloads."""
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

import evaluation_service as evaluation


def percent(value):
    return f"{value:.1%}" if value is not None else "—"


def render_report(report):
    st.caption(f"Created {report['created_at']} · {report['source']} evaluation")
    rows = []
    for model in report["models"]:
        s = model["summary"]
        rows.append({"Model": model["model"], "Completed cases": f"{s['successful']}/{s['cases']}",
                     "Precision": percent(s["precision"]), "Recall": percent(s["recall"]), "F1": percent(s["f1"]),
                     "Owner accuracy": percent(s["owner_accuracy"]), "Date accuracy": percent(s["date_accuracy"]),
                     "Mean seconds": s["mean_seconds"], "Unmatched output": s["unmatched_output"], "Missed": s["missed"]})
    st.dataframe(rows, hide_index=True, alt="Model evaluation scores and response times")
    chart = pd.DataFrame([{"Model": m["model"], "F1": m["summary"]["f1"],
                           "Owner": m["summary"]["owner_accuracy"], "Date": m["summary"]["date_accuracy"]}
                          for m in report["models"] if m["summary"]["f1"] is not None])
    if not chart.empty:
        st.echarts_chart({"dataset": {"source": chart}, "legend": {}, "tooltip": {"trigger": "axis"},
                          "xAxis": {"type": "category"}, "yAxis": {"type": "value", "min": 0, "max": 1,
                          "axisLabel": {"formatter": "percent"}},
                          "series": [{"type": "bar", "name": metric, "encode": {"x": "Model", "y": metric}}
                                     for metric in ("F1", "Owner", "Date")]},
                         alt="F1, owner agreement and date agreement by model")
    st.caption("Topic matching uses keywords. Owner and date agreement use matched actions, including absent values. "
               "Errors are excluded from scores and timing.")
    for model in report["models"]:
        with st.expander(f"Case details · {model['model']}"):
            for result in model["results"]:
                st.write(f"**{result['case']}**")
                if "error" in result:
                    st.error(result["error"])
                else:
                    st.caption(f"Matched {result['matched']}/{result['expected']} · returned {result['returned']}")
                    for issue in result["issues"]:
                        st.write(issue)


def render_performance():
    st.subheader("AI performance")
    st.caption("Compare installed local Ollama models on the same labelled notes. Runs can take several minutes.")
    load_dotenv()
    cases = [c["name"] for c in evaluation.load_cases()]
    with st.form("run_performance_evaluation"):
        models = st.text_input("Local model names", value=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
                               help="Separate installed model names with commas.")
        selected = st.multiselect("Evaluation cases", cases, default=cases[:3])
        run = st.form_submit_button("Run evaluation")
    if run:
        if not selected:
            st.error("Select at least one evaluation case.")
        else:
            progress = st.progress(0, text="Starting local evaluation")
            try:
                report = evaluation.run_benchmark([m.strip() for m in models.split(",")], selected,
                    progress=lambda done, total, label: progress.progress(done / total, text=label))
                evaluation.save_report(report, evaluation.REPORT_DIR)
            except (ValueError, OSError) as exc:
                st.error(str(exc))
            else:
                st.success("Evaluation report saved locally.")
            progress.empty()
    paths = evaluation.list_reports(evaluation.REPORT_DIR)
    if not paths:
        st.info("Run an evaluation to create your first report.")
        return
    selected_path = st.selectbox("Saved reports", paths, format_func=lambda p: p.stem)
    try:
        report = json.loads(Path(selected_path).read_text(encoding="utf-8"))
        if report.get("version") != 1:
            raise ValueError("Unsupported report version.")
        render_report(report)
        markdown = evaluation.report_markdown(report)
    except (ValueError, KeyError, OSError, TypeError) as exc:
        st.error(f"Could not read this report. {exc}")
        return
    st.download_button("Download report as Markdown", markdown, "evaluation.md", "text/markdown")
    st.download_button("Download report as JSON", json.dumps(report, indent=2, ensure_ascii=False),
                       "evaluation.json", "application/json")
