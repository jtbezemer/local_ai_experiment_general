from __future__ import annotations

import asyncio
import json
from pathlib import Path

from benchmark_app import complete, load_models


ROOT = Path(__file__).resolve().parent
INPUT_DIR = ROOT / "data" / "extracted_text"
OUTPUT_DIR = ROOT / "data" / "ground_truth"
PROMPT_PATH = ROOT / "prompt.txt"
MODEL_ID = "foundry-sol-6-1"


async def generate_ground_truth(stems: set[str] | None = None) -> list[tuple[str, str]]:
    if not PROMPT_PATH.is_file():
        raise FileNotFoundError(f"Prompt niet gevonden: {PROMPT_PATH}")
    if not INPUT_DIR.is_dir():
        raise FileNotFoundError(f"Map met geëxtraheerde tekst niet gevonden: {INPUT_DIR}")

    text_files = [path for path in sorted(INPUT_DIR.glob("*.txt")) if stems is None or path.stem in stems]
    if not text_files:
        raise FileNotFoundError(f"Geen tekstbestanden gevonden in {INPUT_DIR}")

    models = {model["id"]: model for model in load_models()}
    model = models.get(MODEL_ID)
    if model is None:
        raise ValueError(f"Model '{MODEL_ID}' ontbreekt in config/models.yaml")

    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    failures: list[tuple[str, str]] = []
    skipped = 0

    for number, text_path in enumerate(text_files, start=1):
        print(f"[{number}/{len(text_files)}] Verwerken: {text_path.name}", flush=True)
        json_path = OUTPUT_DIR / f"{text_path.stem}.json"
        if json_path.is_file():
            try:
                existing_data = json.loads(json_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                existing_data = None
            if isinstance(existing_data, dict):
                skipped += 1
                print(f"Al aanwezig, overgeslagen: {json_path.name}")
                continue
        try:
            document_text = text_path.read_text(encoding="utf-8")
            if not document_text.strip():
                raise ValueError("Het geëxtraheerde tekstbestand is leeg.")

            result = await complete(
                model,
                document_text,
                system=prompt,
                json_mode=True,
            )
            data = json.loads(result["text"])
            if not isinstance(data, dict):
                raise ValueError("De JSON-uitvoer moet een object zijn.")

            temporary_path = json_path.with_suffix(".tmp")
            temporary_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            temporary_path.replace(json_path)
            print(f"Opgeslagen: {json_path.relative_to(ROOT)}")
        except Exception as exc:
            failures.append((text_path.name, str(exc)))
            print(f"Fout bij {text_path.name}: {exc}")

    succeeded = len(text_files) - len(failures) - skipped
    print(
        f"\nKlaar: {succeeded} nieuw verwerkt, {skipped} overgeslagen, "
        f"{len(failures)} mislukt van {len(text_files)} bestanden."
    )
    if failures:
        print("Niet verwerkte bestanden:")
        for filename, error in failures:
            print(f"- {filename}: {error}")
    return failures


if __name__ == "__main__":
    failed_files = asyncio.run(generate_ground_truth())
    if failed_files:
        raise SystemExit(1)
