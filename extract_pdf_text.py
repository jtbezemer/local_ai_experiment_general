from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


ROOT = Path(__file__).resolve().parent
PDF_DIR = ROOT / "data" / "pdfs"
TEXT_DIR = ROOT / "data" / "extracted_text"


def extract_all_pdf_text(stems: set[str] | None = None) -> list[tuple[str, str]]:
    pdf_files = [path for path in sorted(PDF_DIR.glob("*.pdf")) if stems is None or path.stem in stems]
    if not pdf_files:
        raise FileNotFoundError(f"Geen PDF-bestanden gevonden in {PDF_DIR}")
    TEXT_DIR.mkdir(parents=True, exist_ok=True)
    failures: list[tuple[str, str]] = []

    for index, pdf_path in enumerate(pdf_files, start=1):
        print(f"[{index}/{len(pdf_files)}] Tekst extraheren: {pdf_path.name}", flush=True)
        try:
            pages = PdfReader(str(pdf_path)).pages
            page_items = []
            for page_number, page in enumerate(pages, start=1):
                page_text = page.extract_text() or ""
                page_items.append(f"--- PAGE {page_number} ---\n{page_text}")
            text = "\n\n".join(page_items)
            if not text.strip():
                raise ValueError("Geen tekstlaag gevonden; dit PDF-bestand vereist OCR.")
            output_path = TEXT_DIR / f"{pdf_path.stem}.txt"
            temporary_path = output_path.with_suffix(".tmp")
            temporary_path.write_text(text, encoding="utf-8")
            temporary_path.replace(output_path)
            print(f"  Opgeslagen: {output_path.relative_to(ROOT)}")
        except Exception as exc:
            failures.append((pdf_path.name, str(exc)))
            print(f"  Fout: {exc}")

    print(f"\nKlaar: {len(pdf_files) - len(failures)} van {len(pdf_files)} PDF's geëxtraheerd.")
    return failures


if __name__ == "__main__":
    extraction_failures = extract_all_pdf_text()
    if extraction_failures:
        raise SystemExit(1)