from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
RUNS_DIR = ROOT / "data" / "outputs" / "runs"
COMPARISONS_DIR = ROOT / "data" / "outputs" / "comparisons"


def read_json_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def load_run(run_id: str) -> tuple[Path, dict[str, Any]]:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", run_id):
        raise ValueError(f"Invalid run ID: {run_id}")
    run_root = RUNS_DIR / run_id
    manifest_path = run_root / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Run manifest not found: {manifest_path}")
    return run_root, read_json_object(manifest_path)


def index_reports(run_root: Path, manifest: dict[str, Any]) -> dict[str, dict[str, dict[str, Any]]]:
    indexed: dict[str, dict[str, dict[str, Any]]] = {}
    for model_id, model in manifest.get("models", {}).items():
        directory = model.get("artifact_directory", model_id)
        reports_dir = run_root / "models" / directory / "reports"
        indexed[model_id] = {}
        for path in sorted(reports_dir.glob("*.json")):
            try:
                report = read_json_object(path)
            except (OSError, json.JSONDecodeError, ValueError):
                continue
            case_id = str(report.get("case_id") or path.stem)
            indexed[model_id][case_id] = report
    return indexed


def score_dimensions(report: dict[str, Any]) -> dict[str, float]:
    judgment = report.get("judge") or {}
    dimensions = judgment.get("dimensions") or []
    return {
        str(dimension["name"]): float(dimension["score"])
        for dimension in dimensions
        if isinstance(dimension, dict) and "name" in dimension and "score" in dimension
    }


def compare_case_reports(
    baseline: dict[str, Any] | None,
    candidate: dict[str, Any] | None,
) -> dict[str, Any]:
    baseline = baseline or {}
    candidate = candidate or {}
    before_checks = baseline.get("deterministic_checks") or {}
    after_checks = candidate.get("deterministic_checks") or {}
    check_changes = {}
    for check_id in sorted(set(before_checks) | set(after_checks)):
        before = before_checks.get(check_id, {}).get("status", "missing")
        after = after_checks.get(check_id, {}).get("status", "missing")
        check_changes[check_id] = {
            "baseline": before,
            "candidate": after,
            "changed": before != after,
        }

    baseline_score = (baseline.get("judge") or {}).get("score")
    candidate_score = (candidate.get("judge") or {}).get("score")
    baseline_dimensions = score_dimensions(baseline)
    candidate_dimensions = score_dimensions(candidate)
    dimension_changes = {}
    for name in sorted(set(baseline_dimensions) | set(candidate_dimensions)):
        before = baseline_dimensions.get(name)
        after = candidate_dimensions.get(name)
        dimension_changes[name] = {
            "baseline": before,
            "candidate": after,
            "delta": after - before if before is not None and after is not None else None,
        }

    return {
        "baseline_status": baseline.get("status", "missing"),
        "candidate_status": candidate.get("status", "missing"),
        "baseline_judge_status": baseline.get("judge_status", "missing"),
        "candidate_judge_status": candidate.get("judge_status", "missing"),
        "judge_score": {
            "baseline": baseline_score,
            "candidate": candidate_score,
            "delta": candidate_score - baseline_score
            if isinstance(baseline_score, (int, float)) and isinstance(candidate_score, (int, float))
            else None,
        },
        "judge_dimensions": dimension_changes,
        "deterministic_checks": check_changes,
        "baseline_parse_error": baseline.get("candidate_parse_error"),
        "candidate_parse_error": candidate.get("candidate_parse_error"),
    }


def output_digest(report: dict[str, Any]) -> str | None:
    output_file = report.get("output_file")
    if not isinstance(output_file, str):
        return None
    path = (ROOT / output_file).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_identity(manifest: dict[str, Any]) -> dict[str, dict[str, Any]]:
    identity_fields = ("label", "provider", "model")
    return {
        model_id: {field: model.get(field) for field in identity_fields}
        for model_id, model in manifest.get("models", {}).items()
    }


def model_summary(case_results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    common_score_pairs = [
        (result["judge_score"]["baseline"], result["judge_score"]["candidate"])
        for result in case_results.values()
        if isinstance(result["judge_score"].get("baseline"), (int, float))
        and isinstance(result["judge_score"].get("candidate"), (int, float))
    ]
    baseline_scores = [pair[0] for pair in common_score_pairs]
    candidate_scores = [pair[1] for pair in common_score_pairs]
    check_totals: dict[str, dict[str, Any]] = {}
    for result in case_results.values():
        for check_id, change in result["deterministic_checks"].items():
            totals = check_totals.setdefault(check_id, {
                "baseline": {},
                "candidate": {},
                "changed_cases": 0,
            })
            for run_name in ("baseline", "candidate"):
                status = change[run_name]
                totals[run_name][status] = totals[run_name].get(status, 0) + 1
            if change["baseline"] != "missing" and change["candidate"] != "missing":
                totals["changed_cases"] += int(change["changed"])

    baseline_mean = sum(baseline_scores) / len(baseline_scores) if baseline_scores else None
    candidate_mean = sum(candidate_scores) / len(candidate_scores) if candidate_scores else None
    return {
        "case_count": len(case_results),
        "common_scored_case_count": len(common_score_pairs),
        "mean_judge_score": {
            "baseline": round(baseline_mean, 3) if baseline_mean is not None else None,
            "candidate": round(candidate_mean, 3) if candidate_mean is not None else None,
            "delta": round(candidate_mean - baseline_mean, 3)
            if baseline_mean is not None and candidate_mean is not None
            else None,
        },
        "deterministic_checks": check_totals,
    }


def compare_runs(baseline_id: str, candidate_id: str) -> dict[str, Any]:
    baseline_root, baseline_manifest = load_run(baseline_id)
    candidate_root, candidate_manifest = load_run(candidate_id)
    baseline_reports = index_reports(baseline_root, baseline_manifest)
    candidate_reports = index_reports(candidate_root, candidate_manifest)

    warnings = []
    if baseline_manifest.get("legacy_import") or candidate_manifest.get("legacy_import"):
        warnings.append("At least one imported legacy run has no verified original timestamp or configuration fingerprint")
    for field in ("suite_sha256", "prompt_sha256", "evaluations_sha256"):
        if baseline_manifest.get(field) != candidate_manifest.get(field):
            warnings.append(f"{field} differs between runs")
    if set(baseline_manifest.get("case_ids", [])) != set(candidate_manifest.get("case_ids", [])):
        warnings.append("Selected case sets differ; score summaries use only cases present in both runs")
    if baseline_manifest.get("judge") != candidate_manifest.get("judge"):
        warnings.append("Judge configuration differs between runs")
    if model_identity(baseline_manifest) != model_identity(candidate_manifest):
        warnings.append("Test model configuration or deployment differs between runs")

    models = {}
    model_ids = sorted(set(baseline_reports) | set(candidate_reports))
    for model_id in model_ids:
        before_cases = baseline_reports.get(model_id, {})
        after_cases = candidate_reports.get(model_id, {})
        case_results = {}
        for case_id in sorted(set(before_cases) | set(after_cases)):
            before = before_cases.get(case_id)
            after = after_cases.get(case_id)
            result = compare_case_reports(before, after)
            result["baseline_output_sha256"] = output_digest(before or {})
            result["candidate_output_sha256"] = output_digest(after or {})
            case_results[case_id] = result
        models[model_id] = {
            "baseline_model": model_identity(baseline_manifest).get(model_id),
            "candidate_model": model_identity(candidate_manifest).get(model_id),
            "summary": model_summary(case_results),
            "cases": case_results,
        }

    comparison_time = datetime.now(timezone.utc)
    return {
        "comparison_id": f"{baseline_id}__vs__{candidate_id}__{comparison_time.strftime('%Y%m%dT%H%M%S%fZ')}",
        "created_at": comparison_time.isoformat(),
        "baseline_run_id": baseline_id,
        "candidate_run_id": candidate_id,
        "baseline_created_at": baseline_manifest.get("created_at"),
        "candidate_created_at": candidate_manifest.get("created_at"),
        "warnings": warnings,
        "models": models,
    }


def save_comparison(comparison: dict[str, Any]) -> Path:
    COMPARISONS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = COMPARISONS_DIR / f"{comparison['comparison_id']}.json"
    temporary_path = output_path.with_suffix(".tmp")
    temporary_path.write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary_path.replace(output_path)
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare two PDF benchmark runs by model and case.")
    parser.add_argument("baseline_run_id")
    parser.add_argument("candidate_run_id")
    arguments = parser.parse_args()
    comparison = compare_runs(arguments.baseline_run_id, arguments.candidate_run_id)
    output_path = save_comparison(comparison)
    print(f"Saved comparison: {output_path.relative_to(ROOT)}")
    print(f"Models compared: {len(comparison['models'])}")
    print(f"Compatibility warnings: {len(comparison['warnings'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())