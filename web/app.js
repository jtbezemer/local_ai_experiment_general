const API_BASE = "http://127.0.0.1:8766/api/v1";
const state = {
  config: null,
  runs: [],
  pdfRuns: [],
  pdfComparisons: [],
  selectedPdfComparison: null,
  selectedPdfRun: null,
  selectedRun: null,
  selectedCaseId: null,
  activeView: "dashboard",
  pollTimer: null,
  pdfRunPollTimer: null,
  pdfRunPollInterval: null,
};

const byId = (id) => document.getElementById(id);

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);
}

async function api(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  if (!response.ok) {
    let message = `Aanvraag mislukt (${response.status})`;
    try {
      const body = await response.json();
      message = typeof body.detail === "string" ? body.detail : message;
    } catch { /* The response may not contain JSON. */ }
    throw new Error(message);
  }
  return response.json();
}

function setAlert(message = "", isError = false) {
  const banner = byId("alertBanner");
  banner.hidden = !message;
  banner.classList.toggle("is-error", isError);
  banner.textContent = message;
}

function setServiceOnline(online) {
  const status = byId("serviceStatus");
  status.classList.toggle("is-online", online);
  status.classList.toggle("is-offline", !online);
  byId("serviceStatusText").textContent = online ? "Server verbonden" : "Server offline";
  byId("footerApi").textContent = online ? "API VERBONDEN · 127.0.0.1:8766" : "SERVER OFFLINE";
}

function currentSelection() {
  return [...document.querySelectorAll(".model-checkbox:checked")].map((input) => input.value);
}

function renderConfig() {
  if (!state.config) return;
  const suiteSelect = byId("suiteSelect");
  suiteSelect.innerHTML = state.config.suites.map((suite) => (
    `<option value="${escapeHtml(suite.id)}">${escapeHtml(suite.name)} · ${escapeHtml(suite.case_count)} ${suite.case_count === "1" || suite.case_count === 1 ? "testgeval" : "testgevallen"}</option>`
  )).join("");
  suiteSelect.disabled = state.config.suites.length === 0;
  updateSuiteDescription();

  const testModels = state.config.models.filter((model) => model.id !== state.config.judge.model_id);
  byId("modelList").innerHTML = testModels.map((model) => {
    const disabled = model.ready ? "" : "disabled";
    const unready = model.ready ? "" : "is-unready";
    const provider = model.provider === "azure_ai_foundry" ? "AZURE OAUTH" : "OPENAI API";
    const detail = model.provider === "azure_ai_foundry" ? model.model : `${model.model} · ${model.provider}`;
    return `<label class="model-option ${unready}">
      <input class="model-checkbox" type="checkbox" value="${escapeHtml(model.id)}" ${disabled} aria-label="Selecteer ${escapeHtml(model.label)}">
      <span class="model-option-copy">
        <span class="model-option-top"><strong>${escapeHtml(model.label)}</strong><span class="provider-tag">${provider}</span></span>
        <p>${escapeHtml(detail)}</p>
        <span class="model-status">${model.ready ? "GEREED" : escapeHtml(model.message)}</span>
      </span>
    </label>`;
  }).join("") || "<div class='loading-line'>Er zijn geen modellen ingesteld.</div>";

  const judge = state.config.judge;
  const judgeModel = state.config.models.find((model) => model.id === judge.model_id);
  byId("judgeInfo").innerHTML = `<span class="judge-mark" aria-hidden="true">B</span><div><strong>Beoordelaar · ${escapeHtml(judgeModel?.label || judge.model_id)}</strong><span>Score van 0 tot ${escapeHtml(judge.max_score)} met onderbouwing</span></div>`;
  document.querySelectorAll(".model-checkbox").forEach((input) => input.addEventListener("change", onModelSelectionChange));
  updatePdfSuiteMode();
}

function updateSuiteDescription() {
  const suite = state.config?.suites.find((item) => item.id === byId("suiteSelect").value);
  const description = suite?.description || "Testverzamelingen worden geladen uit de map benchmarks.";
  byId("suiteDescription").textContent = suite?.runner === "pdf_extraction"
    ? `${description} Selecteer een bestaande run om de resultaten te bekijken.`
    : description;
}

function updatePdfSuiteMode() {
  const suite = state.config?.suites.find((item) => item.id === byId("suiteSelect").value);
  const isPdfSuite = suite?.runner === "pdf_extraction";
  byId("standardModelControls").hidden = isPdfSuite;
  byId("standardResultsColumn").hidden = isPdfSuite;
  byId("pdfSuiteNotice").hidden = !isPdfSuite;
  byId("pdfSuiteResults").hidden = !isPdfSuite;
  byId("overviewGrid").classList.toggle("is-pdf-suite", isPdfSuite);
  if (isPdfSuite) {
    renderPdfRunSelectors();
    const runId = byId("pdfSuiteRunSelect").value;
    if (runId && state.selectedPdfRun?.run_id !== runId) loadPdfRunDetail(runId);
    else renderPdfRunDetail();
  }
  syncRunButton();
}

function onModelSelectionChange(event) {
  const selected = currentSelection();
  if (selected.length > 3) event.target.checked = false;
  byId("selectedModelCount").textContent = `${currentSelection().length} geselecteerd`;
  syncRunButton();
}

function syncRunButton() {
  const hasSuite = Boolean(byId("suiteSelect").value);
  const selectedSuite = state.config?.suites.find((item) => item.id === byId("suiteSelect").value);
  const readOnlySuite = selectedSuite?.runner === "pdf_extraction";
  const judgeReady = state.config?.models.some((model) => model.id === state.config.judge.model_id && model.ready);
  const active = state.selectedRun && ["queued", "running"].includes(state.selectedRun.status);
  byId("startRunButton").hidden = readOnlySuite;
  byId("startRunButton").disabled = readOnlySuite || !state.config || !hasSuite || currentSelection().length === 0 || !judgeReady || Boolean(active);
}

function statusClass(status) {
  return ["running", "queued"].includes(status) ? "is-running" : `is-${status || "unknown"}`;
}

function statusLabel(status) {
  const labels = {
    queued: "In wachtrij",
    running: "Bezig",
    completed: "Afgerond",
    partial: "Gedeeltelijk afgerond",
    failed: "Mislukt",
    cancelled: "Geannuleerd",
    pending: "In afwachting",
  };
  return Object.hasOwn(labels, status) ? labels[status] : "Onbekend";
}

function formatNumber(value, decimals = 0) {
  return value.toLocaleString("nl-NL", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.valueOf()) ? "—" : date.toLocaleString("nl-NL", { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function compactId(id) { return id ? id.slice(0, 8).toUpperCase() : "—"; }

function pdfRunStatusLabel(status) {
  const labels = {
    running: "Bezig",
    completed: "Afgerond",
    partial: "Gedeeltelijk",
    failed: "Mislukt",
    imported: "Geïmporteerd",
    pending: "In afwachting",
  };
  return labels[status] || "Onbekend";
}

function renderPdfRunOverview() {
  const runs = state.pdfRuns || [];
  byId("pdfRunOverviewCount").textContent = `${runs.length} ${runs.length === 1 ? "run" : "runs"}`;
  byId("pdfRunOverviewTableBody").innerHTML = runs.map((run) => {
    const models = Object.entries(run.model_progress || {}).map(([modelId, progress]) => {
      const label = run.models?.[modelId]?.label || progress.label || modelId;
      const checkSummary = Object.entries(progress.checks || {}).map(([checkId, counts]) => {
        const passed = counts.passed || 0;
        const failed = counts.failed || 0;
        return `${checkId}: ${passed}/${passed + failed} geslaagd`;
      }).join(" · ");
      const score = Number.isFinite(progress.mean_judge_score) ? ` · gem. score ${formatNumber(progress.mean_judge_score, 2)}` : "";
      return `<div class="pdf-model-progress">
        <div><strong>${escapeHtml(label)}</strong><span>${escapeHtml(progress.processed)} / ${escapeHtml(progress.total)} verwerkt · ${escapeHtml(progress.judged)} beoordeeld${escapeHtml(score)}</span></div>
        ${checkSummary ? `<small>${escapeHtml(checkSummary)}</small>` : ""}
      </div>`;
    }).join("");
    const total = Number(run.total_items) || 0;
    const processed = Number(run.processed_items) || 0;
    const width = total ? Math.min(100, Math.round(processed / total * 100)) : 0;
    const status = run.status || "pending";
    return `<tr>
      <td class="pdf-run-id-cell"><strong>${escapeHtml(run.label || run.suite_name || "PDF-benchmark")}</strong><span>${escapeHtml(run.run_id)}</span><small>${formatDate(run.created_at)}${run.legacy_import ? " · legacy-import" : ""}</small></td>
      <td><span class="status-text ${statusClass(status)}">${pdfRunStatusLabel(status)}</span></td>
      <td class="pdf-progress-cell"><span>${escapeHtml(processed)} / ${escapeHtml(total)} modelcases</span><div class="progress-track"><span style="width:${width}%"></span></div></td>
      <td><div class="pdf-run-models">${models || "Geen modelrapporten"}</div></td>
    </tr>`;
  }).join("") || "<tr><td class='empty-cell' colspan='4'>Nog geen PDF-benchmarkruns. Start een run met test_pdf_benchmark.py.</td></tr>";
}

function renderPdfRunDetail() {
  const run = state.selectedPdfRun;
  if (!run) {
    byId("pdfSuiteRunTitle").textContent = "Selecteer een run";
    byId("pdfSuiteRunSummary").innerHTML = "";
    byId("pdfCaseResultsHead").innerHTML = "";
    byId("pdfCaseResultsBody").innerHTML = "<tr><td class='empty-cell'>Selecteer een PDF-run.</td></tr>";
    return;
  }

  const models = Object.entries(run.models || {});
  const runProgress = state.pdfRuns.find((item) => item.run_id === run.run_id);
  const progressByModel = runProgress?.model_progress || {};
  const totalJudged = Object.values(progressByModel).reduce((sum, item) => sum + (item.judged || 0), 0);
  const caseCount = run.case_ids?.length || 0;
  const modelCount = models.length;
  byId("pdfSuiteRunTitle").textContent = `${run.label || run.suite_name || "PDF-vonnisextractie"} · ${run.run_id}`;
  byId("pdfSuiteRunSummary").innerHTML = `
    <div class="pdf-detail-metric"><span>STATUS</span><strong>${pdfRunStatusLabel(run.status)}</strong></div>
    <div class="pdf-detail-metric"><span>DOCUMENTEN</span><strong>${caseCount}</strong></div>
    <div class="pdf-detail-metric"><span>TESTMODELLEN</span><strong>${modelCount}</strong></div>
    <div class="pdf-detail-metric"><span>BEOORDEELD</span><strong>${totalJudged} / ${caseCount * modelCount}</strong></div>`;

  byId("pdfCaseResultsHead").innerHTML = `<tr><th scope="col">DOCUMENT</th>${models.map(([modelId, model]) => (
    `<th scope="col">${escapeHtml(model.label || modelId)}</th>`
  )).join("")}</tr>`;
  byId("pdfCaseResultsBody").innerHTML = (run.case_ids || []).map((caseId) => {
    const modelCells = models.map(([modelId]) => {
      const result = run.case_results?.[caseId]?.[modelId] || { status: "pending", judge_status: "pending" };
      const checks = Object.entries(result.deterministic_checks || {}).map(([checkId, check]) => (
        `<span class="pdf-result-check"><strong>${escapeHtml(checkId)}</strong><span class="check-state is-${escapeHtml(check.status || "unknown")}">${escapeHtml(check.status || "unknown")}</span></span>`
      )).join("");
      const score = Number.isFinite(result.judge_score) ? `${formatNumber(result.judge_score, 1)} / ${escapeHtml(state.config?.judge?.max_score ?? 5)}` : "—";
      const dimensions = (result.judge_dimensions || []).map((dimension) => (
        `<div class="pdf-judge-dimension"><strong>${escapeHtml(dimension.name)} · ${escapeHtml(dimension.score)}</strong><span>${escapeHtml(dimension.rationale)}</span></div>`
      )).join("");
      const issue = result.error || result.candidate_parse_error;
      return `<td><div class="pdf-case-model-result">
        <div class="pdf-case-model-status"><span class="status-text ${statusClass(result.status)}">${pdfRunStatusLabel(result.status)}</span><span class="pdf-case-score">${score}</span></div>
        ${checks ? `<div class="pdf-result-checks">${checks}</div>` : ""}
        ${issue ? `<small class="pdf-case-issue">${escapeHtml(issue)}</small>` : ""}
        ${dimensions ? `<details class="pdf-judge-details"><summary>Judge-dimensies</summary>${dimensions}</details>` : ""}
      </div></td>`;
    }).join("");
    return `<tr><td class="pdf-case-id">${escapeHtml(caseId)}</td>${modelCells}</tr>`;
  }).join("") || `<tr><td class="empty-cell" colspan="${models.length + 1}">Deze run bevat geen testgevallen.</td></tr>`;
}

async function loadPdfRunDetail(runId) {
  if (!runId) {
    state.selectedPdfRun = null;
    renderPdfRunDetail();
    return;
  }
  try {
    state.selectedPdfRun = await api(`/pdf-runs/${encodeURIComponent(runId)}`);
    renderPdfRunDetail();
    setAlert();
  } catch (error) {
    setAlert(error.message, true);
  }
}

function syncPdfRunPolling() {
  const active = state.pdfRuns.some((run) => run.status === "running");
  const interval = active ? 2500 : 10000;
  if (state.pdfRunPollTimer && state.pdfRunPollInterval === interval) return;
  if (state.pdfRunPollTimer) window.clearInterval(state.pdfRunPollTimer);
  state.pdfRunPollInterval = interval;
  state.pdfRunPollTimer = window.setInterval(async () => {
    try {
      state.pdfRuns = await api("/pdf-runs");
      renderPdfRunOverview();
      renderPdfRunSelectors();
      const selectedSuite = state.config?.suites.find((suite) => suite.id === byId("suiteSelect").value);
      const selectedRunId = byId("pdfSuiteRunSelect").value;
      if (selectedSuite?.runner === "pdf_extraction" && selectedRunId
          && (state.selectedPdfRun?.run_id !== selectedRunId || state.selectedPdfRun?.status === "running")) {
        await loadPdfRunDetail(selectedRunId);
      }
      syncPdfRunPolling();
    } catch (error) {
      setAlert(error.message, true);
      window.clearInterval(state.pdfRunPollTimer);
      state.pdfRunPollTimer = null;
      state.pdfRunPollInterval = null;
    }
  }, interval);
}

function renderHistory() {
  const runs = state.runs;
  byId("historyCount").textContent = String(runs.length);
  byId("historyTotal").textContent = `${runs.length} opgeslagen ${runs.length === 1 ? "evaluatie" : "evaluaties"}`;
  byId("historyList").innerHTML = runs.slice(0, 8).map((run) => `
    <button class="history-item ${state.selectedRun?.id === run.id ? "is-selected" : ""}" type="button" data-run-id="${escapeHtml(run.id)}">
      <strong>${escapeHtml(run.suite_name || run.suite_id || "Evaluatie")}</strong>
      <span>${compactId(run.id)} · ${statusLabel(run.status || "queued")}</span>
    </button>`).join("") || "<p class='history-empty'>Afgeronde en actieve evaluaties verschijnen hier.</p>";
  byId("historyTableBody").innerHTML = runs.map((run) => {
    const modelNames = (run.model_ids || []).map((id) => run.model_names?.[id] || state.config?.models.find((model) => model.id === id)?.label || id).join(", ");
    return `<tr>
      <td class="case-id-cell">${compactId(run.id)}</td>
      <td>${escapeHtml(run.suite_name || run.suite_id || "—")}</td>
      <td>${escapeHtml(modelNames || "—")}</td>
      <td><span class="status-text ${statusClass(run.status)}">${statusLabel(run.status)}</span></td>
      <td>${escapeHtml(run.completed_items ?? 0)} / ${escapeHtml(run.total_items ?? 0)}</td>
      <td>${formatDate(run.created_at)}</td>
      <td><button class="open-run-button" type="button" data-run-id="${escapeHtml(run.id)}">Openen</button></td>
    </tr>`;
  }).join("") || "<tr><td class='empty-cell' colspan='7'>Nog geen opgeslagen evaluaties. Start een evaluatie om hier resultaten te zien.</td></tr>";
  document.querySelectorAll("[data-run-id]").forEach((button) => {
    button.addEventListener("click", () => openRun(button.dataset.runId));
  });
}

function responseEntries(testCase) {
  return Object.entries(testCase?.responses || {});
}

function visibleCases() {
  const query = byId("caseSearch").value.trim().toLowerCase();
  return (state.selectedRun?.cases || []).filter((testCase) => {
    if (!query) return true;
    return `${testCase.id} ${(testCase.tags || []).join(" ")}`.toLowerCase().includes(query);
  });
}

function averageScore(testCase) {
  const scores = responseEntries(testCase).map(([, item]) => item.judge?.score).filter((score) => Number.isFinite(score));
  return scores.length ? scores.reduce((sum, score) => sum + score, 0) / scores.length : null;
}

function renderCases() {
  const cases = visibleCases();
  byId("caseCount").textContent = `${cases.length} ${cases.length === 1 ? "testgeval" : "testgevallen"}`;
  byId("caseTableBody").innerHTML = cases.map((testCase) => {
    const responses = responseEntries(testCase);
    const score = averageScore(testCase);
    const tags = (testCase.tags || []).slice(0, 3).map((tag) => `<span class="tag-chip">${escapeHtml(tag)}</span>`).join("");
    return `<tr class="${state.selectedCaseId === testCase.id ? "is-selected" : ""}" data-case-id="${escapeHtml(testCase.id)}" tabindex="0" role="button" aria-label="Bekijk testgeval ${escapeHtml(testCase.id)}">
      <td class="case-id-cell">${escapeHtml(testCase.id)}</td>
      <td><span class="tag-list">${tags || "<span class='tag-chip'>zonder labels</span>"}</span></td>
      <td>${responses.filter(([, item]) => item.status === "completed").length} / ${state.selectedRun?.model_ids?.length || 0}</td>
      <td class="score-cell">${score === null ? "—" : `${formatNumber(score, 1)} / ${escapeHtml(state.selectedRun?.judge_max_score ?? "—")}`}</td>
      <td class="row-arrow" aria-hidden="true">›</td>
    </tr>`;
  }).join("") || `<tr><td class="empty-cell" colspan="5">${state.selectedRun ? "Geen testgevallen gevonden met dit filter." : "Selecteer een eerdere evaluatie of start een nieuwe."}</td></tr>`;
  document.querySelectorAll("[data-case-id]").forEach((row) => {
    row.addEventListener("click", () => selectCase(row.dataset.caseId));
    row.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        selectCase(row.dataset.caseId);
      }
    });
  });
  if (cases.length && !cases.some((testCase) => testCase.id === state.selectedCaseId)) {
    state.selectedCaseId = cases[0].id;
  }
  renderCaseDetail();
}

function renderCaseDetail() {
  const testCase = state.selectedRun?.cases.find((item) => item.id === state.selectedCaseId);
  byId("detailTitle").textContent = "Antwoorddetails";
  byId("detailCaseId").textContent = testCase ? testCase.id : "";
  if (!testCase) {
    byId("caseDetail").className = "case-detail empty-detail";
    byId("caseDetail").textContent = "Selecteer hierboven een testgeval om modelantwoorden en beoordelingen te vergelijken.";
    return;
  }
  const answers = responseEntries(testCase).map(([modelId, result]) => {
    const name = result.model_name || state.selectedRun.model_names?.[modelId] || modelId;
    const score = result.judge?.score;
    const responseContent = result.status === "failed"
      ? `<span class="answer-error">${escapeHtml(result.error || "Aanvraag mislukt")}</span>`
      : escapeHtml(result.text || (result.status === "running" ? "Wachten op antwoord..." : "Geen antwoord opgeslagen."));
    const metrics = result.status === "completed"
      ? `${result.latency_ms ?? "—"} ms · ${result.input_tokens ?? "—"} invoer / ${result.output_tokens ?? "—"} uitvoer`
      : statusLabel(result.status || "pending");
    const feedback = result.judge
      ? `<div class="judge-feedback"><strong>BEOORDELING ${escapeHtml(typeof score === "number" ? score.toLocaleString("nl-NL") : score)} / ${escapeHtml(state.selectedRun.judge_max_score ?? "—")}</strong><p>${escapeHtml(result.judge.rationale)}</p></div>`
      : result.judge_status === "failed" ? `<div class="judge-feedback"><strong>BEOORDELING MISLUKT</strong><p>${escapeHtml(result.judge_error || "Beoordelingsaanvraag mislukt")}</p></div>`
      : result.status === "completed" ? "<div class='judge-feedback'><strong>BEOORDELING IN AFWACHTING</strong><p>De beoordeling verschijnt zodra de beoordelaar klaar is.</p></div>" : "";
    return `<article class="answer-panel"><div class="answer-head"><strong>${escapeHtml(name)}</strong><span class="answer-meta">${metrics}</span></div><div class="answer-body">${responseContent}</div>${feedback}</article>`;
  }).join("");
  byId("caseDetail").className = "case-detail";
  byId("caseDetail").innerHTML = `
    <div class="prompt-block"><span class="block-label">OPDRACHT</span><p>${escapeHtml(testCase.prompt)}</p></div>
    <div class="prompt-block"><span class="block-label">VERWACHTE ANTWOORDLIJN</span><p>${escapeHtml(testCase.outline)}</p></div>
    <div class="answer-grid">${answers || "<p class='empty-detail'>Antwoorden verschijnen tijdens de evaluatie.</p>"}</div>`;
}

function renderMetrics() {
  const run = state.selectedRun;
  if (!run) {
    byId("metricCompleted").textContent = "—";
    byId("metricCompletedCaption").textContent = "Geen evaluatie geselecteerd";
    byId("metricLatency").textContent = "—";
    byId("metricTokens").textContent = "Tokengebruik niet beschikbaar";
    byId("metricScore").textContent = "—";
    byId("metricScoreCaption").textContent = "Van maximaal —";
    byId("metricCost").textContent = "—";
    return;
  }
  const results = (run.cases || []).flatMap((testCase) => responseEntries(testCase).map(([, response]) => response));
  const successful = results.filter((result) => result.status === "completed");
  const latencies = successful.map((result) => result.latency_ms).filter(Number.isFinite);
  const scores = results.map((result) => result.judge?.score).filter(Number.isFinite);
  const costs = results.flatMap((result) => [result.estimated_cost, result.judge?.estimated_cost]).filter(Number.isFinite);
  const inputTokens = results.map((result) => result.input_tokens).filter(Number.isFinite).reduce((sum, value) => sum + value, 0);
  const outputTokens = results.map((result) => result.output_tokens).filter(Number.isFinite).reduce((sum, value) => sum + value, 0);
  const tokenDataAvailable = results.some((result) => Number.isFinite(result.input_tokens) || Number.isFinite(result.output_tokens));
  const responseCount = successful.length;
  byId("metricCompleted").textContent = `${run.completed_items ?? responseCount} / ${run.total_items ?? "—"}`;
  byId("metricCompletedCaption").textContent = `${successful.length} geslaagd · ${results.filter((result) => result.status === "failed").length} mislukt`;
  byId("metricLatency").textContent = latencies.length ? `${Math.round(latencies.reduce((sum, value) => sum + value, 0) / latencies.length)} ms` : "—";
  byId("metricTokens").textContent = tokenDataAvailable ? `${formatNumber(inputTokens)} invoer · ${formatNumber(outputTokens)} uitvoer` : "Tokengebruik niet beschikbaar";
  byId("metricScore").textContent = scores.length ? formatNumber(scores.reduce((sum, value) => sum + value, 0) / scores.length, 2) : "—";
  byId("metricScoreCaption").textContent = `Van maximaal ${run.judge_max_score ?? "—"} · ${scores.length} beoordeeld`;
  byId("metricCost").textContent = costs.length ? `$ ${formatNumber(costs.reduce((sum, value) => sum + value, 0), 4)}` : "—";
}

function renderSelectedRun() {
  const run = state.selectedRun;
  const badge = byId("runStatusBadge");
  badge.textContent = run ? statusLabel(run.status) : "Geen evaluatie";
  badge.className = `run-status-badge ${run ? statusClass(run.status) : ""}`;
  const active = run && ["queued", "running"].includes(run.status);
  byId("runProgress").hidden = !active;
  byId("cancelRunButton").hidden = !active;
  if (active) {
    const total = run.total_items || 0;
    const completed = run.completed_items || 0;
    const percentage = total ? Math.min(100, Math.round(completed / total * 100)) : 0;
    byId("progressBar").style.width = `${percentage}%`;
    byId("progressText").textContent = `${completed} van ${total} modelevaluaties verwerkt, inclusief beoordeling`;
  }
  byId("exportActions").hidden = !run;
  renderMetrics();
  renderCases();
  syncRunButton();
}

async function loadRuns() {
  state.runs = await api("/runs");
  renderHistory();
}

async function openRun(runId) {
  try {
    state.selectedRun = await api(`/runs/${encodeURIComponent(runId)}`);
    state.selectedCaseId = state.selectedRun.cases?.[0]?.id || null;
    setAlert();
    renderSelectedRun();
    renderHistory();
    setView("dashboard");
    if (["queued", "running"].includes(state.selectedRun.status)) startPolling();
    else stopPolling();
  } catch (error) {
    setAlert(error.message, true);
  }
}

function setView(view) {
  state.activeView = view;
  const history = view === "history";
  const comparisons = view === "comparisons";
  byId("dashboardView").hidden = view !== "dashboard";
  byId("historyView").hidden = !history;
  byId("comparisonsView").hidden = !comparisons;
  byId("dashboardNav").classList.toggle("is-active", view === "dashboard");
  byId("historyNav").classList.toggle("is-active", history);
  byId("comparisonsNav").classList.toggle("is-active", comparisons);
  byId("pageTitle").textContent = comparisons ? "Vergelijkingen" : history ? "Geschiedenis" : "Evaluaties";
  byId("pageSubtitle").textContent = comparisons
    ? "Bekijk deterministische checks en judge-scores tussen PDF-runs."
    : history ? "Bekijk opgeslagen resultaten van eerdere evaluaties." : "Voer dezelfde benchmark uit op meerdere modellen en vergelijk de resultaten.";
  byId("currentCrumb").textContent = comparisons ? "VERGELIJKINGEN" : history ? "GESCHIEDENIS" : "EVALUATIES";
}

function renderPdfRunSelectors() {
  const options = state.pdfRuns.map((run) => {
    const modelIds = Object.keys(run.models || {}).join(", ");
    const label = run.label || run.suite_name || "PDF-run";
    return `<option value="${escapeHtml(run.run_id)}">${escapeHtml(label)} · ${escapeHtml(run.run_id)} · ${escapeHtml(run.case_ids?.length || 0)} zaken · ${escapeHtml(modelIds)}</option>`;
  }).join("");
  for (const [id, placeholder] of [
    ["baselineRunSelect", "Selecteer baseline-run"],
    ["candidateRunSelect", "Selecteer nieuwe run"],
  ]) {
    const select = byId(id);
    const previous = select.value;
    select.innerHTML = `<option value="">${placeholder}</option>${options}`;
    if (state.pdfRuns.some((run) => run.run_id === previous)) select.value = previous;
  }
  const pdfRunSelect = byId("pdfSuiteRunSelect");
  const previousPdfRun = pdfRunSelect.value;
  pdfRunSelect.innerHTML = `<option value="">Selecteer PDF-run</option>${options}`;
  if (state.pdfRuns.some((run) => run.run_id === previousPdfRun)) pdfRunSelect.value = previousPdfRun;
  else if (state.pdfRuns.length) pdfRunSelect.value = state.pdfRuns[0].run_id;
  if (!byId("baselineRunSelect").value && state.pdfRuns.length > 1) {
    byId("baselineRunSelect").value = state.pdfRuns[1].run_id;
  }
  if (!byId("candidateRunSelect").value && state.pdfRuns.length) {
    byId("candidateRunSelect").value = state.pdfRuns[0].run_id;
  }
  syncComparisonButton();
}

function syncComparisonButton() {
  const baseline = byId("baselineRunSelect").value;
  const candidate = byId("candidateRunSelect").value;
  byId("createComparisonButton").disabled = !baseline || !candidate || baseline === candidate;
}

function renderPdfComparisonHistory() {
  const select = byId("savedComparisonSelect");
  const previous = select.value;
  select.innerHTML = `<option value="">Kies opgeslagen vergelijking</option>${state.pdfComparisons.map((item) => (
    `<option value="${escapeHtml(item.comparison_id)}">${escapeHtml(item.baseline_run_id)} → ${escapeHtml(item.candidate_run_id)} · ${formatDate(item.created_at)}</option>`
  )).join("")}`;
  if (state.pdfComparisons.some((item) => item.comparison_id === previous)) select.value = previous;
  else if (state.pdfComparisons.length) select.value = state.pdfComparisons[0].comparison_id;
}

function scoreText(value) {
  return Number.isFinite(value) ? formatNumber(value, 2) : "—";
}

function deltaClass(value) {
  if (!Number.isFinite(value) || value === 0) return "delta-neutral";
  return value > 0 ? "delta-positive" : "delta-negative";
}

function deltaText(value) {
  if (!Number.isFinite(value)) return "—";
  return `${value > 0 ? "+" : ""}${formatNumber(value, 2)}`;
}

function localizeComparisonWarning(warning) {
  if (warning.includes("legacy run")) return "Een geïmporteerde run mist de oorspronkelijke datum of configuratievingerafdruk.";
  if (warning.includes("Selected case sets differ")) return "De geselecteerde testgevallen verschillen; scores gebruiken alleen gevallen die in beide runs voorkomen.";
  if (warning.includes("suite_sha256")) return "De benchmarkdefinitie verschilt tussen de runs.";
  if (warning.includes("prompt_sha256")) return "De systeemprompt verschilt tussen de runs.";
  if (warning.includes("evaluations_sha256")) return "De evaluatieregels verschillen tussen de runs.";
  if (warning.includes("Judge configuration")) return "De beoordelaar of beoordelingsinstellingen verschillen tussen de runs.";
  if (warning.includes("Test model configuration")) return "De testmodellen of deployments verschillen tussen de runs.";
  return warning;
}

function renderScoreBar(label, value, kind, maxScore) {
  const width = Number.isFinite(value) ? Math.min(100, Math.max(0, value / maxScore * 100)) : 0;
  return `<div class="score-bar-row">
    <span>${label}</span>
    <div class="score-bar-track" role="img" aria-label="${label}: ${scoreText(value)} van ${maxScore}"><span class="score-bar-fill ${kind}" style="width:${width}%"></span></div>
    <strong>${scoreText(value)}</strong>
  </div>`;
}

function renderPdfComparison() {
  const comparison = state.selectedPdfComparison;
  const warnings = byId("comparisonWarnings");
  const summaries = byId("comparisonModelSummaries");
  const diffPanel = byId("runDiffPanel");
  const empty = byId("comparisonEmpty");
  if (!comparison) {
    warnings.hidden = true;
    summaries.innerHTML = "";
    diffPanel.hidden = true;
    empty.hidden = false;
    return;
  }

  empty.hidden = true;
  warnings.hidden = !comparison.warnings?.length;
  warnings.innerHTML = comparison.warnings?.length
    ? `<strong>Let op</strong>${comparison.warnings.map((warning) => `<span>${escapeHtml(localizeComparisonWarning(warning))}</span>`).join("")}`
    : "";
  summaries.innerHTML = Object.entries(comparison.models || {}).map(([modelId, model]) => {
    const summary = model.summary || {};
    const score = summary.mean_judge_score || {};
    const maxScore = state.config?.judge?.max_score || 5;
    const checkRows = Object.entries(summary.deterministic_checks || {}).map(([checkId, counts]) => {
      const before = Object.entries(counts.baseline || {}).map(([status, count]) => `${count} ${status}`).join(" · ") || "—";
      const after = Object.entries(counts.candidate || {}).map(([status, count]) => `${count} ${status}`).join(" · ") || "—";
      return `<div class="check-summary-row"><span>${escapeHtml(checkId)}</span><span>${escapeHtml(before)} → ${escapeHtml(after)}</span></div>`;
    }).join("");
    return `<article class="panel model-diff-summary">
      <div class="model-diff-head"><div><p class="eyebrow">MODEL</p><h2>${escapeHtml(model.candidate_model?.label || model.baseline_model?.label || modelId)}</h2></div><span class="common-case-count">${escapeHtml(summary.common_scored_case_count ?? 0)} gedeelde beoordelingen</span></div>
      <div class="score-diff"><div><span>Baseline</span><strong>${scoreText(score.baseline)}</strong></div><span class="score-arrow" aria-hidden="true">→</span><div><span>Nieuwe run</span><strong>${scoreText(score.candidate)}</strong></div><div class="score-delta ${deltaClass(score.delta)}"><span>Verschil</span><strong>${deltaText(score.delta)}</strong></div></div>
      <div class="score-chart" aria-label="Gemiddelde judge-score">
        <div class="score-chart-title"><span>GEMIDDELDE JUDGE-SCORE</span><span>0–${escapeHtml(maxScore)}</span></div>
        ${renderScoreBar("Baseline", score.baseline, "is-baseline", maxScore)}
        ${renderScoreBar("Nieuwe run", score.candidate, "is-candidate", maxScore)}
      </div>
      <div class="check-summary">${checkRows || "<span>Geen deterministische checks opgeslagen.</span>"}</div>
    </article>`;
  }).join("");

  const rows = [];
  for (const [modelId, model] of Object.entries(comparison.models || {})) {
    for (const [caseId, result] of Object.entries(model.cases || {})) {
      const checks = Object.entries(result.deterministic_checks || {}).map(([checkId, check]) => (
        `<span class="diff-check"><strong>${escapeHtml(checkId)}</strong> ${escapeHtml(check.baseline)} → ${escapeHtml(check.candidate)}</span>`
      )).join("") || "—";
      const delta = result.judge_score?.delta;
      rows.push(`<tr>
        <td>${escapeHtml(model.candidate_model?.label || model.baseline_model?.label || modelId)}</td>
        <td class="diff-case-id">${escapeHtml(caseId)}</td>
        <td>${escapeHtml(result.baseline_status)} → ${escapeHtml(result.candidate_status)}</td>
        <td class="diff-score">${scoreText(result.judge_score?.baseline)} → ${scoreText(result.judge_score?.candidate)} <span class="score-delta ${deltaClass(delta)}">${deltaText(delta)}</span></td>
        <td><div class="diff-check-list">${checks}</div></td>
      </tr>`);
    }
  }
  byId("runDiffTableBody").innerHTML = rows.join("") || "<tr><td class='empty-cell' colspan='5'>Geen casusrapporten gevonden.</td></tr>";
  byId("diffCaseCount").textContent = `${rows.length} model-cases`;
  diffPanel.hidden = false;
}

async function loadPdfComparisonData() {
  const [runs, comparisons] = await Promise.all([api("/pdf-runs"), api("/pdf-comparisons")]);
  state.pdfRuns = runs;
  state.pdfComparisons = comparisons;
  renderPdfRunOverview();
  renderPdfRunSelectors();
  if (state.config) updatePdfSuiteMode();
  renderPdfComparisonHistory();
  syncPdfRunPolling();
  const selected = state.pdfComparisons.find((item) => item.comparison_id === byId("savedComparisonSelect").value);
  if (selected) await openPdfComparison(selected.comparison_id);
  else renderPdfComparison();
}

async function openPdfComparison(comparisonId) {
  try {
    state.selectedPdfComparison = await api(`/pdf-comparisons/${encodeURIComponent(comparisonId)}`);
    renderPdfComparison();
    setAlert();
  } catch (error) {
    setAlert(error.message, true);
  }
}

async function createPdfComparison() {
  const button = byId("createComparisonButton");
  button.disabled = true;
  setAlert();
  try {
    state.selectedPdfComparison = await api("/pdf-comparisons", {
      method: "POST",
      body: JSON.stringify({
        baseline_run_id: byId("baselineRunSelect").value,
        candidate_run_id: byId("candidateRunSelect").value,
      }),
    });
    state.pdfComparisons = await api("/pdf-comparisons");
    renderPdfComparisonHistory();
    byId("savedComparisonSelect").value = state.selectedPdfComparison.comparison_id;
    renderPdfComparison();
  } catch (error) {
    setAlert(error.message, true);
  } finally {
    syncComparisonButton();
  }
}

function startPolling() {
  stopPolling();
  state.pollTimer = window.setInterval(async () => {
    if (!state.selectedRun) return;
    try {
      state.selectedRun = await api(`/runs/${encodeURIComponent(state.selectedRun.id)}`);
      await loadRuns();
      renderSelectedRun();
      if (!["queued", "running"].includes(state.selectedRun.status)) stopPolling();
    } catch (error) {
      setAlert(error.message, true);
      stopPolling();
    }
  }, 1400);
}

function stopPolling() {
  if (state.pollTimer) window.clearInterval(state.pollTimer);
  state.pollTimer = null;
}

async function startRun() {
  const button = byId("startRunButton");
  button.disabled = true;
  setAlert();
  try {
    const run = await api("/runs", {
      method: "POST",
      body: JSON.stringify({ suite_id: byId("suiteSelect").value, model_ids: currentSelection() }),
    });
    state.selectedRun = run;
    state.selectedCaseId = null;
    renderSelectedRun();
    await loadRuns();
    startPolling();
  } catch (error) {
    setAlert(error.message, true);
  } finally {
    syncRunButton();
  }
}

async function cancelRun() {
  if (!state.selectedRun) return;
  try {
    await api(`/runs/${encodeURIComponent(state.selectedRun.id)}/cancel`, { method: "POST" });
    setAlert("Annulering aangevraagd. De huidige modelaanvraag wordt afgerond voordat de evaluatie stopt.");
  } catch (error) {
    setAlert(error.message, true);
  }
}

function selectCase(caseId) {
  state.selectedCaseId = caseId;
  renderCases();
}

function downloadExport(format) {
  if (!state.selectedRun) return;
  const link = document.createElement("a");
  link.href = `${API_BASE}/runs/${encodeURIComponent(state.selectedRun.id)}/export?format=${format}`;
  link.download = `${state.selectedRun.id}.${format}`;
  document.body.append(link);
  link.click();
  link.remove();
}

async function initialize() {
  byId("dashboardNav").addEventListener("click", () => setView("dashboard"));
  byId("historyNav").addEventListener("click", () => setView("history"));
  byId("comparisonsNav").addEventListener("click", () => setView("comparisons"));
  byId("baselineRunSelect").addEventListener("change", syncComparisonButton);
  byId("candidateRunSelect").addEventListener("change", syncComparisonButton);
  byId("createComparisonButton").addEventListener("click", createPdfComparison);
  byId("savedComparisonSelect").addEventListener("change", (event) => {
    if (event.target.value) openPdfComparison(event.target.value);
    else {
      state.selectedPdfComparison = null;
      renderPdfComparison();
    }
  });
  byId("refreshButton").addEventListener("click", refreshAll);
  byId("suiteSelect").addEventListener("change", () => {
    updateSuiteDescription();
    updatePdfSuiteMode();
  });
  byId("pdfSuiteRunSelect").addEventListener("change", (event) => loadPdfRunDetail(event.target.value));
  byId("startRunButton").addEventListener("click", startRun);
  byId("cancelRunButton").addEventListener("click", cancelRun);
  byId("caseSearch").addEventListener("input", renderCases);
  document.querySelectorAll("[data-export]").forEach((button) => button.addEventListener("click", () => downloadExport(button.dataset.export)));
  await refreshAll();
}

async function refreshAll() {
  try {
    const [config] = await Promise.all([api("/config"), loadRuns(), loadPdfComparisonData()]);
    state.config = config;
    setServiceOnline(true);
    renderConfig();
    renderHistory();
    if (state.selectedRun) renderSelectedRun();
    setAlert();
  } catch (error) {
    setServiceOnline(false);
    setAlert(`${error.message}. Start de benchmark-API op 127.0.0.1:8766 en vernieuw daarna de pagina.`, true);
  }
}

document.addEventListener("DOMContentLoaded", initialize);