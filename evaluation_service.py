"""Run repeatable, local Ollama evaluations and produce portable reports."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from ai_handler import ExtractionError, NoteExtraction, parse_notes
from evaluate_real_world import FIXTURES, RECORDINGS
from evaluate_samples import match_actions, score_actions

REPORT_DIR = Path(__file__).parent / ".runtime" / "evaluations"


def load_cases(names=None):
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))
    if names:
        unknown = set(names) - {case["name"] for case in cases}
        if unknown:
            raise ValueError("Unknown evaluation case: " + ", ".join(sorted(unknown)))
        cases = [case for case in cases if case["name"] in names]
    return cases


def validate_models(models):
    models = list(dict.fromkeys(m.strip() for m in models if m.strip()))
    if not models or len(models) > 5:
        raise ValueError("Choose between one and five local model names.")
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/:-]{0,119}", m)
           or m.casefold().endswith(":cloud") for m in models):
        raise ValueError("Use installed local Ollama model names, without the :cloud tag.")
    return models


def score_case(case, extraction):
    actions, expected = extraction.actions, case["expected"]
    pairs = match_actions(actions, expected)
    matched_actions = {a for a, _ in pairs}
    matched_expected = {e for _, e in pairs}
    issues = []
    for a, e in pairs:
        action, (topic, owner, due) = actions[a], expected[e]
        actual_due = action.due_date.isoformat() if action.due_date else None
        if (action.owner or "").casefold() != (owner or "").casefold():
            issues.append(f"{topic} owner: expected {owner or 'unassigned'}, got {action.owner or 'unassigned'}")
        if actual_due != due:
            issues.append(f"{topic} date: expected {due or 'none'}, got {actual_due or 'none'}")
    issues.extend(f"Unmatched output: {a.title}" for i, a in enumerate(actions) if i not in matched_actions)
    issues.extend(f"Missed topic: {e[0]}" for i, e in enumerate(expected) if i not in matched_expected)
    return {**score_actions(actions, expected), "issues": issues}


def summarize(results):
    successful = [r for r in results if "error" not in r]
    matched = sum(r["matched"] for r in successful)
    expected = sum(r["expected"] for r in successful)
    returned = sum(r["returned"] for r in successful)
    precision = matched / returned if returned else float(expected == 0)
    recall = matched / expected if expected else float(returned == 0)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    times = [r["seconds"] for r in successful if r["seconds"] is not None]
    return {"cases": len(results), "successful": len(successful), "errors": len(results) - len(successful),
            "matched": matched, "expected": expected, "returned": returned,
            "unmatched_output": returned - matched, "missed": expected - matched,
            "precision": round(precision, 3) if successful else None,
            "recall": round(recall, 3) if successful else None, "f1": round(f1, 3) if successful else None,
            "owner_accuracy": round(sum(r["correct_owners"] for r in successful) / matched, 3) if matched else None,
            "date_accuracy": round(sum(r["correct_dates"] for r in successful) / matched, 3) if matched else None,
            "mean_seconds": round(sum(times) / len(times), 2) if times else None}


def run_benchmark(models=None, names=None, *, recorded=False, progress=None, extractor=parse_notes):
    cases = load_cases(names)
    if recorded:
        if models:
            raise ValueError("Recorded evaluations use the models in the saved recordings.")
        records = {r["case"]: r for r in json.loads(RECORDINGS.read_text(encoding="utf-8"))}
        cases = [c for c in cases if c["name"] in records]
        if not cases:
            raise ValueError("No recordings exist for the selected cases.")
        models = sorted({records[c["name"]]["model"] for c in cases})
    else:
        models = validate_models(models or [])
    total = sum(1 for m in models for c in cases if not recorded or records[c["name"]]["model"] == m)
    done, model_results = 0, []
    for model in models:
        results = []
        for case in cases:
            if recorded and records[case["name"]]["model"] != model:
                continue
            started = perf_counter()
            try:
                extraction = (NoteExtraction.model_validate(records[case["name"]]["response"]) if recorded
                              else extractor(case["notes"], model=model))
                result = {"case": case["name"], **score_case(case, extraction)}
            except (ExtractionError, ValueError) as exc:
                result = {"case": case["name"], "error": str(exc)}
            result["seconds"] = None if recorded else round(perf_counter() - started, 2)
            results.append(result)
            done += 1
            if progress:
                progress(done, total, f"{model} · {case['name']}")
        model_results.append({"model": model, "summary": summarize(results), "results": results})
    return {"version": 1, "created_at": datetime.now(timezone.utc).isoformat(),
            "source": "recorded" if recorded else "live", "models": model_results}


def report_markdown(report):
    def pct(value):
        return f"{value:.1%}" if value is not None else "—"

    lines = ["# AI Organiser evaluation", "", f"Created (UTC) · {report['created_at']}",
             f"Source · {report['source']}", "", "| Model | Completed cases | Precision | Recall | F1 | Owner | Date | Mean seconds |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for model in report["models"]:
        s = model["summary"]
        lines.append(f"| {model['model']} | {s['successful']}/{s['cases']} | {pct(s['precision'])} | "
                     f"{pct(s['recall'])} | {pct(s['f1'])} | {pct(s['owner_accuracy'])} | "
                     f"{pct(s['date_accuracy'])} | {s['mean_seconds'] if s['mean_seconds'] is not None else '—'} |")
    lines += ["", "Scores use keyword topic matching. Owner and date agreement are measured on matched actions, "
              "including correctly absent values. Failed cases are excluded from scores and timings. "
              "Unmatched output is a possible extra task, not proof of hallucination."]
    for model in report["models"]:
        lines += ["", f"## {model['model']}", ""]
        s = model["summary"]
        lines.append(f"Matched {s['matched']} of {s['expected']} expected actions. "
                     f"Unmatched outputs {s['unmatched_output']}. Missed topics {s['missed']}. Errors {s['errors']}.")
        for result in model["results"]:
            lines += ["", f"### {result['case']}", ""]
            if "error" in result:
                lines.append(f"Error · {result['error']}")
            else:
                lines.append(f"Matched {result['matched']}/{result['expected']}, returned {result['returned']}.")
                lines.extend(f"- {issue}" for issue in result["issues"])
    return "\n".join(lines) + "\n"


def save_report(report, directory=REPORT_DIR):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    stem = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    path = directory / (stem + ".json")
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    path.with_suffix(".md").write_text(report_markdown(report), encoding="utf-8")
    return path


def list_reports(directory=REPORT_DIR):
    return sorted(Path(directory).glob("*.json"), reverse=True) if Path(directory).exists() else []
