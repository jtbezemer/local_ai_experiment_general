# PDF-vonnisextractie benchmark

PDF's omzetten naar tekst, informatie laten extraheren door verschillende modellen, vergelijken met een ground truth en de resultaten in een HTML-rapport tonen.

## Installatie

Python 3.10 of nieuwer:

```bash
python -m pip install -r requirements.txt
```

## PDF-extractie in drie stappen (notebooks)

Configuratie staat in `pdf_config.yaml` (modellen, ground-truthmodel, judge, rubric, exacte velden); de prompt in `prompt.txt`. Modelaanroepen lopen via `generic_functions.py` (`make_client`, `call_provider`, `extract_json_object`), een kopie uit `lokale-ai-usecases` (branch `afloscapaciteit`) met de extra provider `foundry`. Vooraf: `az login` en `VLAM_API_KEY`.

1. **`01_extractie.ipynb`**: PDF's in `data/pdfs/` naar tekst (`data/extracted_text/`), ontbrekende ground truth genereren (`data/ground_truth/`) en de gekozen modellen laten extraheren naar `data/outputs/runs/<RUN_NAME>/models/<model>/extractions/`.
2. **`02_vergelijking.ipynb`**: extracties vergelijken met de ground truth (deterministische controles + judge-score per dimensie) naar `.../reports/`.
3. **HTML-rapport** in een terminal:

   ```bash
   python generate_report.py run-001               # rapport: data/outputs/reports/run-001.html
   python generate_report.py run-001 run-002       # twee runs naast elkaar, met verschil t.o.v. de eerste
   python generate_report.py run-001 -o rapport.html
   ```

Bestaande resultaten worden overgeslagen, dus opnieuw draaien hervat een onderbroken run. Is de prompt gewijzigd, gebruik dan een nieuwe `RUN_NAME`. De rapportgenerator leest ook runs uit het oudere formaat (`legacy-*`).

## Tests

```bash
python -m unittest discover -s tests -v
```

## Archief

`archief/` bevat de oude dashboard-app (FastAPI-backend, `web/`, `config/`, `benchmarks/`), de oude scripts (`run_pdf_pipeline.py`, `test_pdf_benchmark.py`, `compare_pdf_runs.py`, `extract_pdf_text.py`, `pdf_script.py`), de bijbehorende tests en `plan.md`. Deze zijn niet meer nodig voor bovenstaande flow en niet direct uitvoerbaar vanuit die map; zie `archief/README.md`.

