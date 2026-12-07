import asyncio
import inspect
import json
import tempfile
import unittest
from os import environ
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

from benchmark_app import StartRunRequest, create_client, get_pdf_run, list_pdf_runs, load_judge, load_models, load_suite, load_suites, model_readiness, parse_judgment, render_prompt, start_run
from compare_pdf_runs import compare_case_reports, model_summary
from test_pdf_benchmark import (
    deterministic_checks,
    get_json_path,
    load_pdf_suite,
    parse_model_json,
    save_model_outputs,
    select_suite_cases,
    validate_judge_dimensions,
)


class ConfiguredProviderTests(unittest.TestCase):
    def test_foundry_deployment_names_can_be_overridden(self):
        with patch.dict(environ, {
            "AZURE_GPT_54_DEPLOYMENT": "custom-gpt-deployment",
            "AZURE_SOL_61_DEPLOYMENT": "custom-judge-deployment",
        }):
            models = {model["id"]: model for model in load_models()}
        self.assertEqual(models["foundry-gpt-5"]["deployment"], "custom-gpt-deployment")
        self.assertEqual(models["foundry-sol-6-1"]["deployment"], "custom-judge-deployment")

    def test_vlam_uses_documented_endpoint_and_environment_key(self):
        model = next(model for model in load_models() if model["id"] == "vlam")
        with patch.dict(environ, {"VLAM_API_KEY": "unit-test-only"}):
            with patch("benchmark_app.AsyncOpenAI") as client:
                _, model_name = create_client(model)
        self.assertEqual(model_name, "vlam-llm-medium-prepaid")
        self.assertEqual(client.call_args.kwargs["base_url"], "https://vlam-api.overheid-i.nl/v1")
        self.assertEqual(client.call_args.kwargs["api_key"], "unit-test-only")

    def test_foundry_models_use_oauth_and_separate_deployments(self):
        with patch.dict(environ, {"AZURE_GPT_54_DEPLOYMENT": "", "AZURE_SOL_61_DEPLOYMENT": ""}):
            models = {model["id"]: model for model in load_models()}
        for model_id, deployment in (
            ("foundry-gpt-5", "gpt-5"),
            ("foundry-sol-6-1", "gpt-6.1-sol"),
        ):
            with self.subTest(model=model_id):
                with patch("benchmark_app.DefaultAzureCredential") as credential:
                    with patch("benchmark_app.get_bearer_token_provider") as token_provider:
                        token_provider.return_value = lambda: "test-token"
                        with patch("benchmark_app.AsyncOpenAI") as client:
                            _, model_name = create_client(models[model_id])
                self.assertEqual(model_name, deployment)
                token_provider.assert_called_once_with(credential.return_value, "https://ai.azure.com/.default")
                api_key_provider = client.call_args.kwargs["api_key"]
                self.assertTrue(inspect.iscoroutinefunction(api_key_provider))
                self.assertEqual(asyncio.run(api_key_provider()), "test-token")
                self.assertEqual(client.call_args.kwargs["base_url"], "https://cjib-aif-westeurope-04.openai.azure.com/openai/v1/")
        self.assertEqual(load_judge()["model_id"], "foundry-sol-6-1")


class RunSelectionTests(unittest.IsolatedAsyncioTestCase):
    async def test_rejects_judge_as_a_test_model(self):
        for judge_id in ("foundry-sol-6-1", "foundry-gpt-5"):
            with self.subTest(judge_id=judge_id):
                with patch("benchmark_app.load_judge", return_value={"model_id": judge_id}):
                    with patch("benchmark_app.load_suite") as load_suite:
                        with patch("benchmark_app.persist_run") as persist_run:
                            with self.assertRaises(HTTPException) as raised:
                                await start_run(StartRunRequest(
                                    suite_id="starter", model_ids=["vlam", judge_id],
                                ))
                self.assertEqual(raised.exception.status_code, 400)
                self.assertEqual(raised.exception.detail, "Het beoordelingsmodel kan niet als testmodel worden geselecteerd")
                load_suite.assert_not_called()
                persist_run.assert_not_called()


class JudgmentTests(unittest.TestCase):
    def test_parses_score_rationale_and_dimensions(self):
        result = parse_judgment(
            '{"score": 4, "rationale": "Mostly correct.", '
            '"dimensions": [{"name": "accuracy", "score": 4, "rationale": "One detail is missing."}]}',
            5,
        )

        self.assertEqual(result["score"], 4)
        self.assertEqual(result["dimensions"][0]["name"], "accuracy")

    def test_rejects_scores_outside_configured_scale(self):
        with self.assertRaisesRegex(ValueError, "tussen 0 en 5"):
            parse_judgment('{"score": 6, "rationale": "Too high", "dimensions": []}', 5)

    def test_rejects_incomplete_dimensions(self):
        with self.assertRaisesRegex(ValueError, "Elke beoordelingsdimensie"):
            parse_judgment('{"score": 3, "rationale": "Okay", "dimensions": [{"name": "accuracy"}]}', 5)


class PromptTests(unittest.TestCase):
    def test_renders_case_variables(self):
        prompt = render_prompt({"id": "greeting", "prompt": "Say hello to {name}", "variables": {"name": "Ada"}})
        self.assertEqual(prompt, "Say hello to Ada")

    def test_reports_missing_case_variables(self):
        with self.assertRaisesRegex(ValueError, "Kan opdracht"):
            render_prompt({"id": "greeting", "prompt": "Say hello to {name}"})


class ModelOutputTests(unittest.TestCase):
    def test_yaml_drives_strict_json_and_exact_field_checks(self):
        suite, _ = load_pdf_suite()
        definitions = suite["evaluations"]["deterministic"]
        expected = {"parketnummer": "123/456"}
        candidate = {"parketnummer": "123/456"}
        fenced_response = '```json\n{"parketnummer": "123/456"}\n```'
        checks = deterministic_checks(definitions, expected, candidate, fenced_response)

        self.assertEqual(checks["strict-json"]["status"], "failed")
        self.assertEqual(checks["parketnummer-exact"]["status"], "passed")

    def test_unparseable_response_marks_field_check_not_evaluable(self):
        suite, _ = load_pdf_suite()
        checks = deterministic_checks(
            suite["evaluations"]["deterministic"],
            {"parketnummer": "123/456"},
            None,
            '{"parketnummer": "123/456", // comment\n}',
        )

        self.assertEqual(checks["strict-json"]["status"], "failed")
        self.assertEqual(checks["parketnummer-exact"]["status"], "not_evaluable")

    def test_json_path_supports_nested_fields_and_arrays(self):
        data = {"sanctie": [{"soort_sanctie": "Taakstraf"}]}
        self.assertEqual(get_json_path(data, "$.sanctie[0].soort_sanctie"), "Taakstraf")

    def test_parses_json_fenced_model_output(self):
        self.assertEqual(parse_model_json('```json\n{"parketnummer": "123/456"}\n```'), {"parketnummer": "123/456"})

    def test_saves_extraction_and_raw_response_as_separate_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            output_path = root / "outputs" / "model-output.json"
            response_path = root / "responses" / "raw-response.txt"
            raw_response = '```json\n{"parketnummer": "123/456"}\n```'

            candidate, error = save_model_outputs(output_path, response_path, raw_response)

            self.assertIsNone(error)
            self.assertEqual(candidate, {"parketnummer": "123/456"})
            self.assertEqual(json.loads(output_path.read_text(encoding="utf-8")), candidate)
            self.assertEqual(response_path.read_text(encoding="utf-8"), raw_response)

    def test_run_comparison_reports_check_and_judge_deltas(self):
        baseline = {
            "status": "completed",
            "judge_status": "completed",
            "deterministic_checks": {"parketnummer-exact": {"status": "failed"}},
            "judge": {
                "score": 2,
                "dimensions": [{"name": "Sanctions", "score": 1}],
            },
        }
        candidate = {
            "status": "completed",
            "judge_status": "completed",
            "deterministic_checks": {"parketnummer-exact": {"status": "passed"}},
            "judge": {
                "score": 4,
                "dimensions": [{"name": "Sanctions", "score": 3}],
            },
        }

        comparison = compare_case_reports(baseline, candidate)

        self.assertTrue(comparison["deterministic_checks"]["parketnummer-exact"]["changed"])
        self.assertEqual(comparison["judge_score"]["delta"], 2)
        self.assertEqual(comparison["judge_dimensions"]["Sanctions"]["delta"], 2)

    def test_run_summary_uses_only_cases_scored_in_both_runs(self):
        summary = model_summary({
            "shared": {
                "judge_score": {"baseline": 2, "candidate": 4},
                "deterministic_checks": {
                    "parketnummer-exact": {"baseline": "failed", "candidate": "passed", "changed": True},
                },
            },
            "baseline-only": {
                "judge_score": {"baseline": 5, "candidate": None},
                "deterministic_checks": {
                    "parketnummer-exact": {"baseline": "passed", "candidate": "missing", "changed": True},
                },
            },
        })

        self.assertEqual(summary["common_scored_case_count"], 1)
        self.assertEqual(summary["mean_judge_score"]["baseline"], 2)
        self.assertEqual(summary["mean_judge_score"]["candidate"], 4)
        self.assertEqual(summary["deterministic_checks"]["parketnummer-exact"]["changed_cases"], 1)

    def test_invalid_response_is_kept_as_text_without_fake_json_output(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            output_path = root / "model-output.json"
            response_path = root / "raw-response.txt"
            raw_response = '{"parketnummer": "123/456", // comment\n}'

            candidate, error = save_model_outputs(output_path, response_path, raw_response)

            self.assertIsNone(candidate)
            self.assertIsNotNone(error)
            self.assertFalse(output_path.exists())
            self.assertEqual(response_path.read_text(encoding="utf-8"), raw_response)

    def test_judge_must_return_yaml_defined_dimensions(self):
        dimensions = [{"name": "Accuracy"}, {"name": "Completeness"}]
        judgment = {
            "dimensions": [
                {"name": "Accuracy"},
                {"name": "Completeness"},
            ],
        }
        validate_judge_dimensions(judgment, dimensions)
        judgment["dimensions"].pop()
        with self.assertRaisesRegex(ValueError, "benchmark-YAML"):
            validate_judge_dimensions(judgment, dimensions)


class PdfSuiteVisibilityTests(unittest.TestCase):
    def test_pdf_batch_suite_is_selectable_but_read_only_in_generic_runner(self):
        pdf_suite = next(suite for suite in load_suites() if suite["id"] == "pdf_extraction")
        self.assertEqual(pdf_suite["runner"], "pdf_extraction")
        self.assertEqual(pdf_suite["case_count"], "17")
        with self.assertRaisesRegex(HTTPException, "python test_pdf_benchmark.py"):
            load_suite("pdf_extraction")

    def test_pdf_suite_discovers_new_files_by_matching_basename(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "benchmarks").mkdir()
            (root / "data/pdfs").mkdir(parents=True)
            (root / "data/extracted_text").mkdir(parents=True)
            (root / "data/ground_truth").mkdir(parents=True)
            (root / "prompt.txt").write_text("Extract JSON.", encoding="utf-8")
            (root / "data/pdfs/new-case.pdf").write_bytes(b"%PDF-test")
            (root / "data/pdfs/not-ready.pdf").write_bytes(b"%PDF-test")
            (root / "data/extracted_text/new-case.txt").write_text("Source text", encoding="utf-8")
            (root / "data/ground_truth/new-case.json").write_text('{"parketnummer":"123"}', encoding="utf-8")
            suite_path = root / "benchmarks/pdf_extraction.yaml"
            suite_path.write_text(
                """runner: pdf_extraction
name: PDF tests
system_prompt_file: prompt.txt
case_discovery:
  pdf_directory: data/pdfs
  text_directory: data/extracted_text
  ground_truth_directory: data/ground_truth
models:
  - id: vlam
    directory: vlam
evaluations:
  deterministic:
    - id: strict-json
      rule: strict_json_object
  judge:
    dimensions:
      - name: Accuracy
        criteria: Compare to ground truth.
""",
                encoding="utf-8",
            )

            with patch("test_pdf_benchmark.ROOT", root), patch("test_pdf_benchmark.SUITE_PATH", suite_path):
                suite, _ = load_pdf_suite()

        self.assertEqual([case["id"] for case in suite["cases"]], ["new-case"])
        self.assertEqual(suite["missing_cases"], ["not-ready.pdf"])

    def test_smoke_test_uses_five_distinct_yaml_cases(self):
        suite, _ = load_pdf_suite()
        smoke_suite = select_suite_cases(suite, smoke_test=True)
        case_ids = [case["id"] for case in smoke_suite["cases"]]

        self.assertEqual(len(case_ids), 5)
        self.assertEqual(len(set(case_ids)), 5)


class PdfRunOverviewTests(unittest.IsolatedAsyncioTestCase):
    async def test_overview_aggregates_report_and_check_progress(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            run_root = Path(temporary_directory) / "run-1"
            reports_dir = run_root / "models" / "vlam" / "reports"
            reports_dir.mkdir(parents=True)
            manifest = {
                "run_id": "run-1",
                "label": "Smoke",
                "suite_name": "PDF",
                "status": "running",
                "created_at": "2026-12-03T10:00:00+00:00",
                "case_ids": ["case-1", "case-2"],
                "models": {"vlam": {"label": "VLAM", "artifact_directory": "vlam"}},
            }
            (run_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            reports = (
                {
                    "case_id": "case-1", "status": "completed", "judge_status": "completed",
                    "deterministic_checks": {"parketnummer-exact": {"status": "passed"}},
                },
                {
                    "case_id": "case-2", "status": "failed", "judge_status": "pending",
                    "deterministic_checks": {"parketnummer-exact": {"status": "failed"}},
                },
            )
            for index, report in enumerate(reports, start=1):
                (reports_dir / f"case-{index}.json").write_text(json.dumps(report), encoding="utf-8")

            with patch("benchmark_app.RUNS_DIR", Path(temporary_directory)):
                result = await list_pdf_runs()

        progress = result[0]["model_progress"]["vlam"]
        self.assertEqual(result[0]["processed_items"], 2)
        self.assertEqual(result[0]["total_items"], 2)
        self.assertEqual(progress["judged"], 1)
        self.assertEqual(progress["checks"]["parketnummer-exact"], {"passed": 1, "failed": 1})

    async def test_run_detail_returns_per_case_model_results(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            run_root = Path(temporary_directory) / "run-1"
            reports_dir = run_root / "models" / "vlam" / "reports"
            reports_dir.mkdir(parents=True)
            manifest = {
                "run_id": "run-1", "label": "Smoke", "status": "completed",
                "created_at": "2026-12-03T10:00:00+00:00", "case_ids": ["case-1"],
                "models": {"vlam": {"artifact_directory": "vlam"}},
            }
            (run_root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            report = {
                "status": "completed", "judge_status": "completed",
                "judge": {"score": 4, "dimensions": [{"name": "accuracy", "score": 4, "rationale": "Correct"}]},
                "deterministic_checks": {"parketnummer-exact": {"status": "passed", "passed": True}},
            }
            (reports_dir / "case-1.json").write_text(json.dumps(report), encoding="utf-8")

            with patch("benchmark_app.RUNS_DIR", Path(temporary_directory)):
                result = await get_pdf_run("run-1")

        model_result = result["case_results"]["case-1"]["vlam"]
        self.assertEqual(model_result["judge_score"], 4)
        self.assertEqual(model_result["deterministic_checks"]["parketnummer-exact"]["status"], "passed")


class ModelReadinessTests(unittest.TestCase):
    def test_openai_compatible_model_requires_configured_key(self):
        model = {
            "provider": "openai_compatible",
            "model": "example",
            "base_url": "https://example.test/v1",
            "api_key_env": "BENCH_TEST_API_KEY",
        }
        with patch.dict(environ, {"BENCH_TEST_API_KEY": ""}):
            ready, message = model_readiness(model)

        self.assertFalse(ready)
        self.assertIn("BENCH_TEST_API_KEY", message)


if __name__ == "__main__":
    unittest.main()