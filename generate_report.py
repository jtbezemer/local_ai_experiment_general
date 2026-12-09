"""Stap 3: genereer een zelfstandig HTML-rapport uit de beoordelingen van een of meer runs.

Gebruik:
    python generate_report.py <run>                 # rapport voor een run
    python generate_report.py <basis> <kandidaat>   # runs naast elkaar, met verschil t.o.v. de eerste
    python generate_report.py <run> -o rapport.html

Leest data/outputs/runs/<run>/models/<model>/reports/*.json (gemaakt door notebook 02).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parent
RUNS_DIR = ROOT / "data" / "outputs" / "runs"
REPORTS_DIR = ROOT / "data" / "outputs" / "reports"
CONFIG_PATH = ROOT / "pdf_config.yaml"
RUN_NAME_PATTERN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}")

CSS = """
body{font:14px/1.45 system-ui,sans-serif;margin:0;padding:24px;color:#1f2933;background:#f5f7fa}
main{max-width:1200px;margin:0 auto}
h1{margin:0 0 4px}h2{margin:32px 0 8px;border-bottom:2px solid #d9e2ec;padding-bottom:4px}h4{margin:12px 0 4px}
table{border-collapse:collapse;width:100%;background:#fff;margin:8px 0}
th,td{border:1px solid #d9e2ec;padding:6px 8px;text-align:left;vertical-align:top}
th{background:#e4ebf2}.num{text-align:right;white-space:nowrap}.muted{color:#829ab1}
.good{background:#d9f2e0}.mid{background:#fdf1c7}.bad{background:#f9d5d5}
.bar{background:#e4ebf2;height:8px;border-radius:4px;min-width:80px}.bar span{display:block;height:8px;border-radius:4px}
.bar .good{background:#2f9e5b}.bar .mid{background:#e0a800}.bar .bad{background:#d64545}
details{background:#fff;border:1px solid #d9e2ec;border-radius:4px;margin:6px 0;padding:6px 10px}
summary{cursor:pointer;font-weight:600}.chip{display:inline-block;margin:0 4px;padding:0 6px;border-radius:10px;font-weight:400}
.error{color:#b42318}.columns{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:12px}
.block{border-left:3px solid #9fb3c8;padding-left:10px}.meta{color:#52606d}
"""


def esc(value: Any) -> str:
    return html.escape(str(value))


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def max_score() -> float:
    try:
        return float(yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))["judge"]["max_score"])
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError):
        return 5.0


# --- Data lezen en samenvatten ------------------------------------------------

def load_run(run_name: str) -> dict[str, Any]:
    """Lees een run: manifest (optioneel) en alle beoordelingen per model."""
    if not RUN_NAME_PATTERN.fullmatch(run_name):
        raise ValueError(f"Ongeldige run-naam: {run_name}")
    root = RUNS_DIR / run_name
    if not root.is_dir():
        raise FileNotFoundError(f"Run niet gevonden: {root}")
    manifest = read_json(root / "manifest.json") or {}
    labels = {model_id: (model or {}).get("label") for model_id, model in (manifest.get("models") or {}).items()}
    models: dict[str, dict[str, Any]] = {}
    for model_dir in sorted(path for path in (root / "models").glob("*") if path.is_dir()):
        reports = {}
        for path in sorted((model_dir / "reports").glob("*.json")):
            report = read_json(path)
            if report:
                reports[str(report.get("case_id") or path.stem)] = report
        models[model_dir.name] = {"label": labels.get(model_dir.name) or model_dir.name, "reports": reports}
    return {"name": run_name, "label": manifest.get("label"), "created_at": manifest.get("created_at"), "models": models}


def judge_score(report: dict[str, Any]) -> float | None:
    score = (report.get("judge") or {}).get("score")
    return float(score) if isinstance(score, (int, float)) else None


def summarize_model(reports: dict[str, dict[str, Any]]) -> dict[str, Any]:
    scores = [score for report in reports.values() if (score := judge_score(report)) is not None]
    dimensions: dict[str, list[float]] = {}
    checks: dict[str, dict[str, int]] = {}
    latencies = []
    for report in reports.values():
        for item in (report.get("judge") or {}).get("dimensions") or []:
            if isinstance(item.get("score"), (int, float)):
                dimensions.setdefault(str(item["name"]), []).append(float(item["score"]))
        for check_id, check in (report.get("deterministic_checks") or {}).items():
            entry = checks.setdefault(check_id, {"passed": 0, "total": 0})
            entry["total"] += 1
            entry["passed"] += check.get("passed") is True
        latency = (report.get("model_metrics") or {}).get("latency_ms")
        if isinstance(latency, (int, float)):
            latencies.append(latency / 1000)
    return {
        "cases": len(reports),
        "judged": len(scores),
        "failed": sum(report.get("status") == "failed" for report in reports.values()),
        "mean_score": mean(scores) if scores else None,
        "dimensions": {name: mean(values) for name, values in dimensions.items()},
        "checks": checks,
        "mean_latency_s": mean(latencies) if latencies else None,
    }


def summary_rows(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Platte samenvatting per model (handig als DataFrame in notebook 02)."""
    rows = []
    for model_id, model in run["models"].items():
        summary = summarize_model(model["reports"])
        row = {
            "model": model["label"],
            "documenten": summary["cases"],
            "beoordeeld": summary["judged"],
            "mislukt": summary["failed"],
            "gem_score": round(summary["mean_score"], 2) if summary["mean_score"] is not None else None,
            "gem_latentie_s": round(summary["mean_latency_s"], 1) if summary["mean_latency_s"] is not None else None,
        }
        row.update({f"check {cid}": f"{c['passed']}/{c['total']}" for cid, c in summary["checks"].items()})
        row.update({f"dimensie {name}": round(value, 2) for name, value in summary["dimensions"].items()})
        rows.append(row)
    return rows


# --- HTML ---------------------------------------------------------------------

def score_class(score: float | None, top: float) -> str:
    if score is None:
        return "muted"
    ratio = score / top
    return "good" if ratio >= 0.8 else "mid" if ratio >= 0.5 else "bad"


def fmt(value: float | None, digits: int = 2) -> str:
    return "–" if value is None else f"{value:.{digits}f}"


def score_cell(score: float | None, top: float) -> str:
    return f'<td class="num {score_class(score, top)}">{fmt(score)}</td>'


def bar_cell(score: float | None, top: float) -> str:
    if score is None:
        return '<td class="num muted">–</td>'
    width = round(100 * score / top)
    return (f'<td><div class="bar"><span class="{score_class(score, top)}" style="width:{width}%"></span></div>'
            f'<div class="num">{fmt(score)} / {top:g}</div></td>')


def table(headers: list[str], rows: list[str]) -> str:
    head = "".join(f"<th>{esc(header)}</th>" for header in headers)
    return f"<table><tr>{head}</tr>{''.join(rows)}</table>"


def overview_section(columns: list[dict[str, Any]], top: float) -> str:
    rows = []
    for column in columns:
        summary = column["summary"]
        checks = ", ".join(f"{esc(cid)}: {c['passed']}/{c['total']}" for cid, c in summary["checks"].items()) or "–"
        rows.append(
            f"<tr><td>{esc(column['label'])}</td><td class='num'>{summary['cases']}</td>"
            f"<td class='num'>{summary['judged']}</td><td class='num'>{summary['failed']}</td>"
            f"{bar_cell(summary['mean_score'], top)}<td class='num'>{fmt(summary['mean_latency_s'], 1)}</td>"
            f"<td>{checks}</td></tr>"
        )
    headers = ["Run · model", "Documenten", "Beoordeeld", "Mislukt", "Gem. score", "Gem. latentie (s)", "Controles (geslaagd/totaal)"]
    return "<h2>Overzicht per model</h2>" + table(headers, rows)


def dimension_section(columns: list[dict[str, Any]], top: float) -> str:
    names = list(dict.fromkeys(name for column in columns for name in column["summary"]["dimensions"]))
    rows = [
        f"<tr><td>{esc(name)}</td>"
        + "".join(score_cell(column["summary"]["dimensions"].get(name), top) for column in columns)
        + "</tr>"
        for name in names
    ]
    return "<h2>Gemiddelde score per dimensie</h2>" + table(["Dimensie", *(column["label"] for column in columns)], rows)


def comparison_section(runs: list[dict[str, Any]], columns: list[dict[str, Any]]) -> str:
    baseline = runs[0]["name"]
    base_columns = {column["model_id"]: column for column in columns if column["run"] == baseline}
    rows = []
    for column in columns:
        base = base_columns.get(column["model_id"])
        if column["run"] == baseline or base is None:
            continue
        pairs = [(judge_score(base["reports"][case_id]), judge_score(report)) for case_id, report in column["reports"].items()
                 if case_id in base["reports"]]
        pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
        if not pairs:
            continue
        before, after = mean(a for a, _ in pairs), mean(b for _, b in pairs)
        delta = after - before
        rows.append(
            f"<tr><td>{esc(column['model_label'])}</td><td>{esc(baseline)}</td><td>{esc(column['run'])}</td>"
            f"<td class='num'>{len(pairs)}</td><td class='num'>{before:.2f}</td><td class='num'>{after:.2f}</td>"
            f"<td class='num {'good' if delta > 0 else 'bad' if delta < 0 else ''}'>{delta:+.2f}</td></tr>"
        )
    if not rows:
        return "<h2>Vergelijking</h2><p class='muted'>Geen documenten met scores in beide runs.</p>"
    headers = ["Model", "Basis", "Kandidaat", "Gemeenschappelijke documenten", "Gem. score basis", "Gem. score kandidaat", "Verschil"]
    return "<h2>Vergelijking t.o.v. de eerste run</h2>" + table(headers, rows)


def case_block(column: dict[str, Any], report: dict[str, Any] | None, top: float) -> str:
    if report is None:
        return f"<div class='block'><h4>{esc(column['label'])}</h4><p class='muted'>Niet beschikbaar.</p></div>"
    score = judge_score(report)
    latency_ms = (report.get("model_metrics") or {}).get("latency_ms")
    latency = fmt(latency_ms / 1000, 1) if isinstance(latency_ms, (int, float)) else "–"
    parts = [f"<h4>{esc(column['label'])}</h4>",
             f"<p class='meta'>Status: {esc(report.get('status', '?'))} · judge: {esc(report.get('judge_status', '?'))}"
             f" · score: <span class='chip {score_class(score, top)}'>{fmt(score)}</span>"
             f" · latentie: {latency} s</p>"]
    for key in ("error", "judge_error", "candidate_parse_error"):
        if report.get(key):
            parts.append(f"<p class='error'>{esc(key)}: {esc(report[key])}</p>")
    judge = report.get("judge") or {}
    if judge.get("rationale"):
        parts.append(f"<p>{esc(judge['rationale'])}</p>")
    if judge.get("dimensions"):
        rows = [f"<tr><td>{esc(item.get('name'))}</td>{score_cell(item.get('score'), top)}<td>{esc(item.get('rationale', ''))}</td></tr>"
                for item in judge["dimensions"]]
        parts.append(table(["Dimensie", "Score", "Toelichting"], rows))
    checks = report.get("deterministic_checks") or {}
    if checks:
        rows = []
        for check_id, check in checks.items():
            detail = "; ".join(f"{key}: {json.dumps(check[key], ensure_ascii=False)}" for key in ("expected", "actual", "error", "reason")
                               if check.get(key) is not None)
            rows.append(f"<tr><td>{esc(check_id)}</td><td class='{'good' if check.get('passed') else 'bad'}'>{esc(check.get('status'))}</td><td>{esc(detail)}</td></tr>")
        parts.append(table(["Controle", "Status", "Details"], rows))
    return f"<div class='block'>{''.join(parts)}</div>"


def cases_section(columns: list[dict[str, Any]], top: float) -> str:
    case_ids = sorted({case_id for column in columns for case_id in column["reports"]})
    items = []
    for case_id in case_ids:
        chips = "".join(
            f"<span class='chip {score_class(judge_score(column['reports'].get(case_id, {})), top)}'>"
            f"{esc(column['label'])}: {fmt(judge_score(column['reports'].get(case_id, {})))}</span>"
            for column in columns
        )
        blocks = "".join(case_block(column, column["reports"].get(case_id), top) for column in columns)
        items.append(f"<details><summary>{esc(case_id)} {chips}</summary><div class='columns'>{blocks}</div></details>")
    return f"<h2>Per document ({len(case_ids)})</h2>" + "".join(items)


def build_report(run_names: list[str]) -> str:
    runs = [load_run(name) for name in run_names]
    multiple = len(runs) > 1
    columns = []
    for run in runs:
        for model_id, model in run["models"].items():
            columns.append({
                "run": run["name"], "model_id": model_id, "model_label": model["label"],
                "label": f"{run['name']} · {model['label']}" if multiple else model["label"],
                "reports": model["reports"], "summary": summarize_model(model["reports"]),
            })
    if not any(column["reports"] for column in columns):
        raise ValueError(f"Geen beoordelingen gevonden in: {', '.join(run_names)}. Voer eerst notebook 02 uit.")
    top = max_score()
    run_info = "".join(
        f"<li><strong>{esc(run['name'])}</strong>{' – ' + esc(run['label']) if run['label'] else ''}"
        f"{' (aangemaakt ' + esc(run['created_at']) + ')' if run['created_at'] else ''}</li>"
        for run in runs
    )
    body = [f"<h1>PDF-vonnisextractie: rapport</h1><p class='meta'>Gegenereerd op {datetime.now():%Y-%m-%d %H:%M}. "
            f"Scores lopen van 0 tot {top:g}.</p><ul>{run_info}</ul>",
            overview_section(columns, top), dimension_section(columns, top)]
    if multiple:
        body.append(comparison_section(runs, columns))
    body.append(cases_section(columns, top))
    return (f"<!DOCTYPE html><html lang='nl'><head><meta charset='utf-8'><title>PDF-extractie rapport</title>"
            f"<style>{CSS}</style></head><body><main>{''.join(body)}</main></body></html>")


def main() -> int:
    parser = argparse.ArgumentParser(description="Genereer een HTML-rapport voor een of meer runs.")
    parser.add_argument("runs", nargs="+", metavar="RUN", help="Run-naam; bij meerdere runs is de eerste de basis voor de vergelijking.")
    parser.add_argument("-o", "--output", help="Uitvoerbestand (standaard data/outputs/reports/<runs>.html).")
    arguments = parser.parse_args()
    try:
        report = build_report(arguments.runs)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Rapport niet gemaakt: {exc}", file=sys.stderr)
        return 1
    output = Path(arguments.output) if arguments.output else REPORTS_DIR / f"{'_vs_'.join(arguments.runs)}.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    print(f"Rapport opgeslagen: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
