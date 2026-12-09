# Model Bench

A local-first LLM benchmark runner with a browser dashboard. It runs configurable YAML cases against up to three models, evaluates each answer with a judge model, saves run records locally, and exports JSON or CSV.

The dashboard uses Dutch labels, status messages, dates, and number formatting. API field names, stored status codes, and JSON/CSV export schemas remain unchanged. Benchmark prompts, expected outlines, generated answers, judge instructions, and provider error details retain their original language; changing the display language does not alter the benchmark tasks or judging behavior.

## Requirements

- Python 3.10 or newer
- A VLAM API key with Partner-I network access and the configured Azure AI Foundry deployments
- For Azure AI Foundry OAuth, an identity supported by `DefaultAzureCredential` (for example, Azure CLI sign-in with `az login`)

## Start

From the project directory, create and activate a virtual environment, then install dependencies:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the API in one terminal:

```powershell
python -m uvicorn benchmark_app:app --host 127.0.0.1 --port 8766
```

Start the dashboard in another terminal:

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory web
```

Open <http://127.0.0.1:8765>. The API is available at <http://127.0.0.1:8766>; both servers bind to loopback and are not exposed to the LAN.

## Configure models

`config/models.yaml` now configures these connections:

| Purpose | Configuration ID | Model/deployment | Authentication |
| --- | --- | --- | --- |
| Tested model | `vlam` | `vlam-llm-medium-prepaid` | `VLAM_API_KEY` environment variable |
| Tested model | `foundry-gpt-5-4` | Model `gpt-5.4`, deployment `gpt-5` | Microsoft Entra OAuth |
| Judge | `foundry-sol-6-1` | `gpt-6.1-sol` | Microsoft Entra OAuth |

Both Foundry entries use `https://cjib-aif-westeurope-04.openai.azure.com/openai/v1/`. Deployment names must match the deployments in your Azure resource; the configured names are defaults, not a verification that those models are deployed or accessible.

Before starting the API, run the following in the same PowerShell terminal. The key prompt is masked and the key is not written to a file or command history:

```powershell
$env:VLAM_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "VLAM API key" -AsSecureString)).Password
az login
python -m uvicorn benchmark_app:app --host 127.0.0.1 --port 8766
```

If the Azure deployment names differ, set these optional overrides before launching the API:

```powershell
$env:AZURE_GPT_54_DEPLOYMENT = "your-gpt-5-deployment-name"
$env:AZURE_SOL_61_DEPLOYMENT = "your-gpt-6.1-sol-deployment-name"
```

The runner uses `DefaultAzureCredential` and requests a Microsoft Entra token for `https://ai.azure.com/.default`. Install Azure CLI if needed and sign in with an identity authorized to call both deployments. No Foundry API key is needed. The dashboard never receives the configured credential values; do not put keys in YAML or commit them.

VLAM uses `https://vlam-api.overheid-i.nl/v1` with bearer authentication. As described in `vlam-docs.md`, it is reachable only from Partner-I (including an approved VPN), and the Rijksdienst Root CA must be trusted by the Python HTTP client. If a custom CA bundle is required, set `SSL_CERT_FILE` to an approved PEM bundle before starting the API; do not disable certificate verification. Configuration readiness in the dashboard does not verify connectivity, model access, or token acquisition.

The judge is selected separately in `config/judge.yaml` and now points to `foundry-sol-6-1`. The configured judge is excluded from the dashboard's test-model choices, and the API rejects requests that include it as a tested model. It remains visible in the separate judge information panel and judges answers automatically.

Judging sends each case outline and candidate answer, including VLAM answers, to Azure AI Foundry. Ensure that this transfer is permitted for your benchmark data. Run files remain local, but model inference and judging use the configured remote services. Costs remain unavailable until you configure verified per-token pricing.

## Tests

```powershell
python -m unittest discover -s tests -v
```

Dashboard selection tests use Node.js's built-in test runner:

```bash
node --test tests/test_dashboard.js
```

Provider wiring tests mock SDK clients and do not send live requests or use real credentials.

## Cases and results

Add `.yaml` or `.yml` files to `benchmarks/`. Each suite needs a `name` and a non-empty `cases` list. Every case needs a unique `id`, a `prompt`, and an `outline`; optional `variables` use Python format placeholders such as `{topic}`, and `tags` are shown in the dashboard.

Run files are written incrementally to `results/` as JSON, including prompts, raw model and judge outputs, metrics, and errors. The dashboard can download a run as JSON or CSV. Results and secrets are intended to remain on this machine; result files are ignored by Git.

### PDF extraction suite

The file-based PDF batch suite is configured in `benchmarks/pdf_extraction.yaml`. It discovers PDFs by matching files in `data/pdfs/`, `data/extracted_text/`, and `data/ground_truth/`; its YAML holds the model list, deterministic rules, and judge rubric. Each execution has a unique ID and is stored under `data/outputs/runs/<run-id>/`: `manifest.json` tracks configuration hashes, selected cases, model/deployment IDs, judge, status, and timestamps; each model has separate `json/`, `responses/`, and `reports/` folders. Invalid model JSON is retained as raw text and reported as a failed strict-JSON check rather than written as a misleading extraction file.

For a complete upload-to-results run, put PDFs in `data/pdfs/`, make sure the API is running, provide the VLAM key and Azure sign-in, then run `python run_pdf_pipeline.py`. It extracts all PDFs, generates only missing ground truths with Sol 6.1, then tests VLAM and GPT-5 and judges their responses. Use `--skip-ground-truth` to reuse existing ground truths; every uploaded PDF must then already have a matching text and ground-truth file. Use `--limit N` (or `-n N`) to process only the first N PDFs, e.g. `python run_pdf_pipeline.py -n 3`. New run IDs are generated automatically; pass `--run-id <id>` to resume the same configuration. The older `python test_pdf_benchmark.py` command still runs only cases that already have matching text and ground truth. Compare two runs with `python compare_pdf_runs.py <baseline-run-id> <candidate-run-id>`; comparison reports are stored under `data/outputs/comparisons/`.

While a benchmark is running, its manifest and per-case reports update the **Evaluaties** overview automatically. The `PDF-vonnisextractie` suite in the dashboard selector is a read-only results view; the pipeline script starts PDF jobs. Comparisons are viewed under **Vergelijkingen**.

PDF batch runs appear at the top of the dashboard’s **Evaluaties** view with overall progress and per-model processed, judged, score, and deterministic-check counts. The run list refreshes every 10 seconds while idle and every 2.5 seconds while a run is active. Run comparisons can be created and viewed under **Vergelijkingen**. Select a baseline and candidate run, create the comparison, then review per-model judge-score bars, deterministic-check counts, compatibility warnings, and per-case differences. Previously saved comparisons can be reopened from the same view.


## API

- `GET /api/v1/health`
- `GET /api/v1/config`
- `GET /api/v1/runs`
- `POST /api/v1/runs`
- `GET /api/v1/runs/{run_id}`
- `POST /api/v1/runs/{run_id}/cancel`
- `GET /api/v1/runs/{run_id}/export?format=json|csv`