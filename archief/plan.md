# LLM Benchmarking App: Build Plan

## Goal

Build a local-first framework for running the same configurable benchmark cases against three LLMs, reviewing their answers and metrics in an HTML dashboard, and evaluating answers with a judge LLM. Keep the provider count configurable so adding or replacing models does not require changing the benchmark workflow.

Use Promptfoo as product inspiration for configuration-driven evaluations, provider setup, and readable result comparisons. Implement an original UI and code; do not copy its assets or source.

## Proposed Architecture

- **Dashboard:** Static HTML, CSS, and JavaScript for configuring and inspecting runs. For same-machine use, serve it with `python -m http.server 8765 --bind 127.0.0.1`.
- **Benchmark service:** A local service/runner owns provider calls, YAML validation, orchestration, scoring, and result persistence. The static file server alone cannot run these tasks or keep provider credentials secret. The dashboard calls this service through a small, versioned HTTP API.
- **Provider adapters:** A common interface hides provider-specific request and response formats. Prioritize OAuth authentication for Azure AI Foundry, then support API-key providers and self-hosted OpenAI-compatible endpoints. Make provider-specific OAuth flows an explicit adapter capability rather than assuming every OAuth provider works the same way.
- **Configuration and data:** Keep model/provider configuration, benchmark case YAML, and judge settings separate. Store run results locally in a documented format that the dashboard can reload.

Keep the service bound to localhost by default. Binding the static dashboard to `0.0.0.0` makes it reachable from other machines; LAN use should be deliberately configured, with authentication and network protections before exposing any service that can trigger model calls.

## Core Workflows

1. Configure up to three models, credentials, and optional per-model parameters.
2. Select a YAML benchmark suite and validate it before starting a run.
3. Run each case against each selected model, recording the prompt, response, status, timing, token counts, and estimated cost when provider data permits.
4. Send responses and the case's expected outline/rubric to the configured judge model. Save the judge's score and rationale separately from the original response.
5. Review side-by-side answers and aggregate metrics in the dashboard; inspect individual cases and export results.

## Initial Configuration Shape

Proposed files:

```text
config/models.yaml
config/judge.yaml
benchmarks/<suite>.yaml
results/<run-id>.json
```

`models.yaml` should identify each model, its provider/adapter, model name, endpoint where applicable, and non-secret options. Read API keys and OAuth credentials from environment variables or a local secrets mechanism; never put credential values in committed YAML. A benchmark suite should define a name, cases with stable IDs, inputs, optional variables/tags, and an expected outline or rubric for judging. Validate files against a schema and report the exact file and field when invalid.

## Dashboard Scope

- Model and suite selection, with clear configuration/validation errors.
- Run controls and status for queued, running, completed, and failed cases.
- Summary metrics: completion/error counts, latency, token usage, estimated cost, judge score, and per-model comparisons where the data is available.
- Case-level side-by-side response view, expected outline, judge score, and judge rationale.
- Filters for model, tag, status, and score; sortable tables and run history.
- Export a run as JSON and CSV.
- Responsive layout and accessible controls; show missing or provider-reported metrics as unavailable rather than inventing values.

## Evaluation Rules

- Keep judge instructions and scoring scale in `judge.yaml`, independently configurable from benchmark cases.
- Ask the judge for structured output (score, rationale, and any rubric dimensions) and validate it before saving.
- Preserve raw model outputs and judge outputs so scores can be audited or re-evaluated.
- Include judge model/version and evaluation settings in each run record.
- Treat LLM judging as an estimate: show the rubric and rationale, and allow human review. Avoid comparing scores across runs unless the judge configuration is the same.

## Build Phases

### 1. Foundation and contracts

- Choose the language/runtime and define the provider, case, run, result, and judge interfaces.
- Create schemas and sample model, judge, and benchmark YAML files.
- Validate configuration and add unit tests for valid and invalid examples.

### 2. Benchmark runner

- Implement provider adapters and credential loading without logging secrets.
- Execute a single case against one model, then expand to the configured model set and suite.
- Add timeouts, retries for transient errors, concurrency limits, cancellation, and per-case failure isolation.
- Persist run metadata and results; test with mocked providers before using live APIs.

### 3. Judge and metrics

- Implement structured judge requests, output validation, and rubric scoring.
- Normalize provider-reported tokens and latency; calculate cost only when pricing is configured and disclose estimates.
- Test missing usage data, malformed judge output, provider errors, and repeat evaluations.

### 4. Dashboard

- Build the run setup, progress, comparison, case inspection, history, and export views against the service API.
- Verify loading, empty, partial-failure, and completed states, plus desktop and mobile layouts.

### 5. Hardening and documentation

- Document installation, configuration, credential setup, starting the service/dashboard, and importing/exporting runs.
- Review network exposure, CORS, input validation, secret redaction, and stored result contents.
- Run an end-to-end test with mocked providers, then a small opt-in live-provider smoke test.

## MVP Acceptance Criteria

- A user can configure three models without editing application code and run the same YAML suite against them.
- At least one adapter works for each supported authentication/deployment category, with provider-specific limitations documented.
- Invalid suite/model/judge configuration is caught before a run and identifies the relevant field.
- The judge evaluates each successful response against the case outline and saves structured, inspectable results.
- The dashboard can compare responses, show available metrics and failures, reload prior runs, and export results.
- Credentials are not stored in benchmark results or exposed to the browser, and the runner is not unintentionally exposed to the network.

## Confirmed Decisions

- The app is for same-machine use only. Bind the dashboard and benchmark service to localhost; do not expose them to the LAN by default.
- Python is the preferred runtime for the benchmark service. Another runtime is acceptable only if a concrete requirement makes it a better fit.
- Prioritize OAuth when calling models through Azure AI Foundry. OAuth flows and token acquisition must follow the supported Azure identity mechanism for the target environment.
- Keep run data and secrets local. JSON and CSV exports are sufficient for the first version.
