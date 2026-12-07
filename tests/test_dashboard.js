const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const test = require("node:test");

const source = fs.readFileSync(path.join(__dirname, "../web/app.js"), "utf8");

test("the configured judge is not selectable but still controls run readiness", () => {
  for (const judgeId of ["judge", "candidate"]) {
    const elements = new Map();
    const document = {
      getElementById(id) {
        if (!elements.has(id)) elements.set(id, { value: "starter", hidden: false, classList: { toggle() {} } });
        return elements.get(id);
      },
      querySelectorAll(selector) {
        return selector === ".model-checkbox:checked" ? [{ value: "other" }] : [];
      },
      addEventListener() {},
    };
    const context = vm.createContext({ document });
    vm.runInContext(source, context);
    vm.runInContext(`
      state.config = {
        suites: [{ id: "starter", name: "Starter", case_count: 1 }],
        models: ["judge", "candidate", "other"].map((id) => ({
          id, label: id, model: id, ready: true, provider: "openai_compatible",
        })),
        judge: { model_id: ${JSON.stringify(judgeId)}, max_score: 5 },
      };
      renderConfig();
    `, context);
    const choices = elements.get("modelList").innerHTML;
    assert.ok(!choices.includes(`value="${judgeId}"`));
    for (const id of ["judge", "candidate", "other"].filter((id) => id !== judgeId)) {
      assert.ok(choices.includes(`value="${id}"`));
    }
    assert.ok(elements.get("judgeInfo").innerHTML.includes(`Beoordelaar · ${judgeId}`));
    assert.equal(elements.get("startRunButton").disabled, false);

    vm.runInContext(`
      state.config.models.find((model) => model.id === state.config.judge.model_id).ready = false;
      syncRunButton();
    `, context);
    assert.equal(elements.get("startRunButton").disabled, true);
  }
});

test("Dutch status labels and formatting preserve internal status codes", () => {
  const context = vm.createContext({ document: { addEventListener() {} } });
  vm.runInContext(source, context);
  const expected = {
    queued: "In wachtrij", running: "Bezig", completed: "Afgerond",
    partial: "Gedeeltelijk afgerond", failed: "Mislukt",
    cancelled: "Geannuleerd", pending: "In afwachting",
  };
  for (const [status, label] of Object.entries(expected)) {
    assert.equal(vm.runInContext(`statusLabel("${status}")`, context), label);
  }
  assert.equal(vm.runInContext('statusLabel("unrecognized")', context), "Onbekend");
  assert.equal(vm.runInContext('statusClass("completed")', context), "is-completed");
  assert.equal(vm.runInContext('statusClass("running")', context), "is-running");
  assert.equal(vm.runInContext("formatNumber(1234.5, 2)", context), "1.234,50");
  assert.equal(vm.runInContext('formatDate("invalid")', context), "—");
  assert.match(vm.runInContext('formatDate("2026-11-18T12:00:00")', context), /18 nov/);
});

test("Dutch results include localized scores, history, errors, and empty states", () => {
  const elements = new Map();
  const context = vm.createContext({
    document: {
      getElementById(id) {
        if (!elements.has(id)) elements.set(id, { value: "" });
        return elements.get(id);
      },
      querySelectorAll() { return []; },
      addEventListener() {},
    },
  });
  vm.runInContext(source, context);
  vm.runInContext(`
    renderMetrics();
    renderCases();
  `, context);
  assert.equal(elements.get("metricCompletedCaption").textContent, "Geen evaluatie geselecteerd");
  assert.ok(elements.get("caseTableBody").innerHTML.includes("Selecteer een eerdere evaluatie"));
  vm.runInContext(`
    state.selectedRun = {
      id: "12345678", status: "completed", model_ids: ["candidate"], judge_max_score: 5,
      cases: [{
        id: "example", prompt: "Original prompt", outline: "Original outline", tags: [],
        responses: {
          candidate: {
            status: "completed", text: "Original answer", latency_ms: 100,
            input_tokens: 1234, output_tokens: 50, estimated_cost: 0.125,
            judge: { score: 4.5, rationale: "Original rationale" },
          },
        },
      }],
    };
    state.runs = [state.selectedRun];
    renderHistory();
    renderMetrics();
    renderCases();
  `, context);
  assert.equal(elements.get("metricScore").textContent, "4,50");
  assert.equal(elements.get("metricCost").textContent, "$ 0,1250");
  assert.equal(elements.get("metricTokens").textContent, "1.234 invoer · 50 uitvoer");
  assert.ok(elements.get("historyTableBody").innerHTML.includes("Afgerond"));
  assert.ok(elements.get("caseDetail").innerHTML.includes("BEOORDELING 4,5 / 5"));
  for (const text of ["Original prompt", "Original outline", "Original answer", "Original rationale"]) {
    assert.ok(elements.get("caseDetail").innerHTML.includes(text));
  }
  assert.equal(vm.runInContext("state.selectedRun.status", context), "completed");
  vm.runInContext(`
    const result = state.selectedRun.cases[0].responses.candidate;
    delete result.judge;
    result.judge_status = "failed";
    result.judge_error = "Original provider error";
    renderCaseDetail();
  `, context);
  assert.ok(elements.get("caseDetail").innerHTML.includes("BEOORDELING MISLUKT"));
  assert.ok(elements.get("caseDetail").innerHTML.includes("Original provider error"));
});

test("the comparison view renders score bars and per-case check changes", () => {
  const elements = new Map();
  const context = vm.createContext({
    document: {
      getElementById(id) {
        if (!elements.has(id)) elements.set(id, { classList: { toggle() {} } });
        return elements.get(id);
      },
      addEventListener() {},
    },
  });
  vm.runInContext(source, context);
  vm.runInContext(`
    state.config = { judge: { max_score: 5 } };
    state.selectedPdfComparison = {
      warnings: ["Selected case sets differ; score summaries use only cases present in both runs"],
      models: {
        vlam: {
          candidate_model: { label: "VLAM" },
          summary: {
            common_scored_case_count: 1,
            mean_judge_score: { baseline: 2, candidate: 4, delta: 2 },
            deterministic_checks: {
              "parketnummer-exact": {
                baseline: { failed: 1 }, candidate: { passed: 1 }, changed_cases: 1,
              },
            },
          },
          cases: {
            "case-1": {
              baseline_status: "completed", candidate_status: "completed",
              judge_score: { baseline: 2, candidate: 4, delta: 2 },
              deterministic_checks: {
                "parketnummer-exact": { baseline: "failed", candidate: "passed", changed: true },
              },
            },
          },
        },
      },
    };
    renderPdfComparison();
  `, context);
  const summaryHtml = elements.get("comparisonModelSummaries").innerHTML;
  assert.ok(summaryHtml.includes("score-bar-fill is-baseline"));
  assert.ok(summaryHtml.includes("score-bar-fill is-candidate"));
  assert.ok(summaryHtml.includes("+2,00"));
  assert.ok(elements.get("comparisonWarnings").innerHTML.includes("De geselecteerde testgevallen verschillen"));
  assert.ok(elements.get("runDiffTableBody").innerHTML.includes("failed → passed"));
  assert.equal(elements.get("runDiffPanel").hidden, false);
});

test("comparison navigation hides the ordinary dashboard and history views", () => {
  const elements = new Map();
  const context = vm.createContext({
    document: {
      getElementById(id) {
        if (!elements.has(id)) {
          const classes = new Set();
          elements.set(id, {
            classList: { toggle(name, active) { if (active) classes.add(name); else classes.delete(name); } },
            hasClass(name) { return classes.has(name); },
          });
        }
        return elements.get(id);
      },
      addEventListener() {},
    },
  });
  vm.runInContext(source, context);
  vm.runInContext('setView("comparisons")', context);
  assert.equal(elements.get("dashboardView").hidden, true);
  assert.equal(elements.get("historyView").hidden, true);
  assert.equal(elements.get("comparisonsView").hidden, false);
  assert.equal(elements.get("pageTitle").textContent, "Vergelijkingen");
  assert.equal(elements.get("comparisonsNav").hasClass("is-active"), true);
  assert.equal(elements.get("dashboardNav").hasClass("is-active"), false);
});

test("the Evaluaties page renders PDF run progress and model check summaries", () => {
  const elements = new Map();
  const context = vm.createContext({
    document: {
      getElementById(id) {
        if (!elements.has(id)) elements.set(id, { classList: { toggle() {} } });
        return elements.get(id);
      },
      addEventListener() {},
    },
  });
  vm.runInContext(source, context);
  vm.runInContext(`
    state.pdfRuns = [{
      run_id: "run-1", label: "Smoke", status: "running", created_at: "2026-12-03T10:00:00Z",
      processed_items: 1, total_items: 2, case_ids: ["case-1", "case-2"],
      models: { vlam: { label: "VLAM" } },
      model_progress: {
        vlam: {
          label: "VLAM", processed: 1, total: 2, judged: 1, mean_judge_score: 4,
          checks: { "parketnummer-exact": { passed: 1, failed: 0 } },
        },
      },
    }];
    renderPdfRunOverview();
  `, context);
  const html = elements.get("pdfRunOverviewTableBody").innerHTML;
  assert.ok(html.includes("1 / 2 modelcases"));
  assert.ok(html.includes("VLAM"));
  assert.ok(html.includes("parketnummer-exact: 1/1 geslaagd"));
});

test("selecting PDF-vonnisextractie opens its saved per-case results", () => {
  const elements = new Map();
  const context = vm.createContext({
    document: {
      getElementById(id) {
        if (!elements.has(id)) elements.set(id, {
          value: id === "suiteSelect" ? "pdf_extraction" : "",
          hidden: false,
          innerHTML: "",
          classList: { toggle() {} },
          addEventListener() {},
        });
        return elements.get(id);
      },
      querySelectorAll() { return []; },
      addEventListener() {},
    },
  });
  vm.runInContext(source, context);
  vm.runInContext(`
    state.config = {
      suites: [
        { id: "starter", name: "Starter", case_count: "3", runner: "standard" },
        { id: "pdf_extraction", name: "PDF-vonnisextractie", case_count: "17", runner: "pdf_extraction", description: "PDF suite" },
      ],
      models: [{ id: "vlam", label: "VLAM", ready: true }, { id: "judge", label: "Sol", ready: true }],
      judge: { model_id: "judge", max_score: 5 },
    };
    state.pdfRuns = [{ run_id: "run-1", label: "Smoke", case_ids: ["case-1"], models: { vlam: { label: "VLAM" } } }];
    state.selectedPdfRun = {
      run_id: "run-1", label: "Smoke", status: "completed", case_ids: ["case-1"],
      models: { vlam: { label: "VLAM" } },
      case_results: {
        "case-1": {
          vlam: {
            status: "completed", judge_status: "completed", judge_score: 4,
            deterministic_checks: { "parketnummer-exact": { status: "passed" } },
          },
        },
      },
    };
    renderConfig();
  `, context);
  assert.equal(elements.get("pdfSuiteResults").hidden, false);
  assert.equal(elements.get("standardResultsColumn").hidden, true);
  assert.equal(elements.get("startRunButton").hidden, true);
  assert.ok(elements.get("pdfCaseResultsBody").innerHTML.includes("parketnummer-exact"));
  assert.ok(elements.get("pdfCaseResultsBody").innerHTML.includes("passed"));
});
