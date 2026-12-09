from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from benchmark_app import load_models, model_readiness
from extract_pdf_text import PDF_DIR, TEXT_DIR, extract_all_pdf_text
from pdf_script import generate_ground_truth
from test_pdf_benchmark import load_pdf_suite, run_benchmark, run_id_or_new


ROOT = Path(__file__).resolve().parent
GROUND_TRUTH_DIR = ROOT / "data" / "ground_truth"
REQUIRED_MODELS = ("vlam", "foundry-gpt-5", "foundry-sol-6-1")


def preflight_models() -> None:
    models = {str(model["id"]): model for model in load_models()}
    for model_id in REQUIRED_MODELS:
        model = models.get(model_id)
        if model is None:
            raise RuntimeError(f"Model '{model_id}' ontbreekt in config/models.yaml")
        ready, message = model_readiness(model)
        if not ready:
            raise RuntimeError(f"{model_id} is niet gereed: {message}")


def validate_document_coverage(pdf_stems: set[str]) -> None:
    missing_text = sorted(stem for stem in pdf_stems if not (TEXT_DIR / f"{stem}.txt").is_file())
    missing_truth = sorted(stem for stem in pdf_stems if not (GROUND_TRUTH_DIR / f"{stem}.json").is_file())
    if missing_text or missing_truth:
        details = []
        if missing_text:
            details.append("geëxtraheerde tekst ontbreekt: " + ", ".join(missing_text))
        if missing_truth:
            details.append("ground truth ontbreekt: " + ", ".join(missing_truth))
        raise RuntimeError("Niet alle PDF's zijn voorbereid; " + "; ".join(details))


async def run_pipeline(run_id: str | None, run_label: str | None, skip_ground_truth: bool, limit: int | None = None) -> int:
    preflight_models()
    pdf_files = sorted(PDF_DIR.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"Geen PDF-bestanden gevonden in {PDF_DIR}")
    if limit is not None:
        pdf_files = pdf_files[:limit]
    stems = {path.stem for path in pdf_files}

    print(f"PDF-pipeline gestart voor {len(pdf_files)} bestanden.", flush=True)
    extraction_failures = extract_all_pdf_text(stems)
    if extraction_failures:
        raise RuntimeError(f"{len(extraction_failures)} PDF-bestanden konden niet worden geëxtraheerd; zie de foutregels hierboven.")

    if skip_ground_truth:
        print("Ground-truthgeneratie overgeslagen op verzoek.", flush=True)
    else:
        print("Ontbrekende ground truth genereren met Sol 6.1.", flush=True)
        ground_truth_failures = await generate_ground_truth(stems)
        if ground_truth_failures:
            raise RuntimeError(f"{len(ground_truth_failures)} ground truths konden niet worden gegenereerd.")

    validate_document_coverage(stems)
    suite, _ = load_pdf_suite()
    suite["cases"] = [case for case in suite["cases"] if str(case["id"]) in stems]
    selected_run_id = run_id_or_new(run_id)
    print(
        f"Start benchmarkrun {selected_run_id} voor {len(suite['cases'])} documenten "
        "tegen VLAM en GPT-5; resultaten verschijnen in de app zodra de run start.",
        flush=True,
    )
    return await run_benchmark(smoke_test=False, run_id=selected_run_id, run_label=run_label, case_ids=stems)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extraheer PDF's, genereer ontbrekende ground truth met Sol 6.1 en benchmark VLAM/GPT-5."
    )
    parser.add_argument("--run-id", help="Optionele vaste run-id; dezelfde id hervat een bestaande run.")
    parser.add_argument("--run-label", help="Optionele leesbare omschrijving voor het dashboard.")
    parser.add_argument(
        "--skip-ground-truth",
        action="store_true",
        help="Gebruik alleen bestaande ground-truth JSON-bestanden; faal als een PDF geen ground truth heeft.",
    )
    parser.add_argument(
        "-n", "--limit", type=int, metavar="N",
        help="Verwerk alleen de eerste N PDF's (alfabetisch gesorteerd).",
    )
    arguments = parser.parse_args()
    if arguments.limit is not None and arguments.limit < 1:
        parser.error("--limit moet minimaal 1 zijn")
    selected_run_id = run_id_or_new(arguments.run_id)
    return asyncio.run(run_pipeline(selected_run_id, arguments.run_label, arguments.skip_ground_truth, arguments.limit))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"PDF-pipeline gestopt: {exc}")
        raise SystemExit(1) from exc