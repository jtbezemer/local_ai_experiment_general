import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import generate_report
import pdf_functions

GROUND_TRUTH = {"parketnummer": "23-001", "sanctie": "2 maanden"}
JUDGE_DIMENSIONS = [item["name"] for item in pdf_functions.load_config()["judge"]["dimensions"]]


def fake_ask_model(model_id, prompt, system, json_mode=False):
    if model_id == pdf_functions.load_config()["judge"]["model"]:
        return {"text": json.dumps({
            "score": 4,
            "rationale": "goed",
            "dimensions": [{"name": name, "score": 4, "rationale": "ok"} for name in JUDGE_DIMENSIONS],
        })}
    text = {"vlam": "```json\n{\"parketnummer\": \"23-001\"}\n```", "foundry-gpt-5": "geen json"}.get(model_id, json.dumps(GROUND_TRUTH))
    return {"text": text, "e2e_latency_s": 1.5, "output_tokens_est": 42.0}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "text").mkdir()
        (root / "truth").mkdir()
        (root / "text" / "doc1.txt").write_text("vonnis tekst", encoding="utf-8")
        (root / "truth" / "doc1.json").write_text(json.dumps(GROUND_TRUTH), encoding="utf-8")
        patches = [
            patch.object(pdf_functions, "TEXT_DIR", root / "text"),
            patch.object(pdf_functions, "GROUND_TRUTH_DIR", root / "truth"),
            patch.object(pdf_functions, "RUNS_DIR", root / "runs"),
            patch.object(generate_report, "RUNS_DIR", root / "runs"),
            patch.object(pdf_functions, "ask_model", side_effect=fake_ask_model),
        ]
        self.ask_model = [p.start() for p in patches][-1]
        for p in patches:
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        self.root = root

    def test_extraction_evaluation_and_report(self):
        self.assertEqual(pdf_functions.run_extraction("run-a", ["vlam", "foundry-gpt-5"], ["doc1"]), [])
        extraction = pdf_functions.read_json(self.root / "runs" / "run-a" / "models" / "vlam" / "extractions" / "doc1.json")
        self.assertEqual(extraction["output"], {"parketnummer": "23-001"})
        self.assertEqual(extraction["metrics"], {"latency_ms": 1500, "output_tokens": 42})
        unparsable = pdf_functions.read_json(self.root / "runs" / "run-a" / "models" / "foundry-gpt-5" / "extractions" / "doc1.json")
        self.assertIsNone(unparsable["output"])

        self.assertEqual(pdf_functions.evaluate_run("run-a"), [])
        vlam = pdf_functions.read_json(self.root / "runs" / "run-a" / "models" / "vlam" / "reports" / "doc1.json")
        self.assertEqual(vlam["status"], "completed")
        self.assertEqual(vlam["judge"]["score"], 4.0)
        # Gebruik van codefences: lenient geparsed maar niet strikt JSON; parketnummer klopt wel.
        self.assertEqual(vlam["deterministic_checks"]["strict-json"]["status"], "failed")
        self.assertEqual(vlam["deterministic_checks"]["parketnummer-exact"]["status"], "passed")
        other = pdf_functions.read_json(self.root / "runs" / "run-a" / "models" / "foundry-gpt-5" / "reports" / "doc1.json")
        self.assertEqual(other["deterministic_checks"]["parketnummer-exact"]["status"], "not_evaluable")
        self.assertIn("candidate_parse_error", other)

        report = generate_report.build_report(["run-a"])
        self.assertIn("doc1", report)
        self.assertIn("4.00", report)

    def test_existing_results_are_skipped_unless_forced(self):
        pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])
        pdf_functions.evaluate_run("run-a")
        calls = self.ask_model.call_count
        pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])
        pdf_functions.evaluate_run("run-a")
        self.assertEqual(self.ask_model.call_count, calls)
        pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"], force=True)
        self.assertEqual(self.ask_model.call_count, calls + 1)

    def test_failed_model_call_is_recorded_and_retried(self):
        self.ask_model.side_effect = RuntimeError("netwerkfout")
        failures = pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])
        self.assertEqual(failures, [("vlam", "doc1", "netwerkfout")])
        self.ask_model.side_effect = fake_ask_model
        self.assertEqual(pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"]), [])

    def test_changed_prompt_requires_new_run(self):
        pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])
        with patch.object(pdf_functions, "read_system_prompt", return_value="andere prompt"):
            with self.assertRaises(ValueError):
                pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])

    def test_invalid_run_name_is_rejected(self):
        with self.assertRaises(ValueError):
            pdf_functions.run_dir("../buiten")

    def test_report_escapes_untrusted_content(self):
        pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])
        pdf_functions.evaluate_run("run-a")
        path = self.root / "runs" / "run-a" / "models" / "vlam" / "reports" / "doc1.json"
        report = pdf_functions.read_json(path)
        report["judge"]["rationale"] = "<script>alert(1)</script>"
        pdf_functions.write_json(path, report)
        html = generate_report.build_report(["run-a"])
        self.assertNotIn("<script>alert(1)</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_report_compares_two_runs(self):
        for name in ("run-a", "run-b"):
            pdf_functions.run_extraction(name, ["vlam"], ["doc1"])
            pdf_functions.evaluate_run(name)
        html = generate_report.build_report(["run-a", "run-b"])
        self.assertIn("Vergelijking t.o.v. de eerste run", html)

    def test_report_without_evaluations_fails_clearly(self):
        pdf_functions.run_extraction("run-a", ["vlam"], ["doc1"])
        with self.assertRaisesRegex(ValueError, "notebook 02"):
            generate_report.build_report(["run-a"])


class JudgmentTests(unittest.TestCase):
    def test_parse_judgment_requires_exact_dimensions(self):
        text = json.dumps({"score": 3, "rationale": "x", "dimensions": [{"name": "A", "score": 3, "rationale": "y"}]})
        with self.assertRaises(ValueError):
            pdf_functions.parse_judgment(text, 5, ["A", "B"])
        self.assertEqual(pdf_functions.parse_judgment(text, 5, ["A"])["score"], 3.0)

    def test_parse_judgment_rejects_out_of_range_score(self):
        text = json.dumps({"score": 9, "rationale": "x", "dimensions": []})
        with self.assertRaises(ValueError):
            pdf_functions.parse_judgment(text, 5, [])

    def test_get_json_path_supports_nested_keys_and_indexes(self):
        data = {"a": {"b": [{"c": 1}]}}
        self.assertEqual(pdf_functions.get_json_path(data, "a.b[0].c"), 1)
        self.assertIs(pdf_functions.get_json_path(data, "a.b[3].c"), pdf_functions.MISSING)


if __name__ == "__main__":
    unittest.main()
