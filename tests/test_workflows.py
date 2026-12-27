"""Exercise workflow boundaries with no connected instruments."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import numpy as np
from CVLabWorkflows import workflow_executer as runner

ROOT = Path(__file__).resolve().parents[1]


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.backend = Path(temp.name)
        templates = self.backend / "data" / "aisuggestions"
        templates.mkdir(parents=True)
        (templates / "context_template_analysis.json").write_text("{}")
        self.recipe = self.backend / "sample.json"
        self.experiment = runner.load_json(ROOT / "docs/examples/demo-solution.json")
        self.recipe.write_text(json.dumps(self.experiment))
        self.args = ["--backend", str(self.backend)]
        home = self.backend / "workflows"
        env = patch.dict(os.environ, CVLAB_WORKFLOWS_DIR=str(home))
        env.start()
        self.addCleanup(env.stop)
        self.run_dir = home / "results" / "sample"

    def test_physical_run_cancelled_before_device_creation(self):
        args = runner.parse_args(self.args + ["run", str(self.recipe)])
        with patch.dict(os.environ, CVLAB_SIMULATION="0"), patch(
            "builtins.input", return_value="no"
        ), patch("CVLabWorkflowsCore.operations.Station") as station, self.assertLogs(level="ERROR"):
            with self.assertRaisesRegex(RuntimeError, "cancelled"):
                runner.execute(args)
            station.assert_not_called()

    def test_report_missing_data_never_starts_a_run(self):
        args = runner.parse_args(self.args + ["report", str(self.recipe)])
        with self.assertRaises(FileNotFoundError):
            runner.execute(args)
        self.assertFalse(self.run_dir.exists())

    def test_both_modes_and_report_regeneration(self):
        for mode in ("analyte_in_electrolyte", "analyte_on_working_electrode"):
            with self.subTest(mode=mode):
                self.exercise_mode(mode)
                self.run_dir = self.run_dir.with_name("sample_2")
        self.assertFalse((self.backend / "results").exists())

    def exercise_mode(self, mode):
        self.experiment["experiment_mode"] = mode
        self.recipe.write_text(json.dumps(self.experiment))
        station = Mock()
        dose = {"outcomes": ["salt", "10 mg"]}
        station.prepare_blank.return_value = [dose]
        station.prepare_sample.return_value = [dose, dose]
        readings = (np.array([0, 1]), np.array([0, 0.1]), np.array([1, 1]), 7, 6, 20, 21)
        station.analise_blank.return_value = readings
        station.analise_sample.return_value = readings
        with patch.dict(os.environ, CVLAB_SIMULATION="1"), patch(
            "CVLabWorkflowsCore.operations.Station", return_value=station
        ) as factory, patch("CVLabWorkflowsCore.workflow_helpers.generate_report") as report, patch(
            "builtins.input", return_value=""
        ) as prompt, patch(
            "time.sleep"
        ):
            runner.execute(
                runner.parse_args(self.args + ["run", str(self.recipe), "--report-number", "1"])
            )
            factory.assert_called_once_with(self.backend, True)
            coating = mode == "analyte_on_working_electrode"
            self.assertEqual(station.cast_working_electrode.called, coating)
            self.assertEqual(prompt.call_count, 2 if coating else 0)
            names = [call[0] for call in station.method_calls]
            self.assertLess(names.index("analise_blank"), names.index("analise_sample"))
            self.assertEqual(names[-1], "home_arm")
            self.assertTrue((self.run_dir / "logs/workflow.log").exists())
            saved = self.run_dir / "input/sample.json"
            with patch.dict(os.environ, CVLAB_SIMULATION="0"):
                runner.execute(
                    runner.parse_args(
                        self.args
                        + ["report", str(saved), "--model", "mini", "--report-number", "2"]
                    )
                )
            factory.assert_called_once()
            self.assertEqual(report.call_count, 2)
            args = report.call_args.args
            self.assertTrue(args[1]["is_simulated"])
            self.assertEqual(args[1]["cv_blank_raw"]["cycles"], 5)
            self.assertEqual(args[1]["cv_raw"]["cycles"], 2)
            self.assertEqual((args[3], args[5]), ("mini", 2))

    def test_invalid_cartridge_is_rejected(self):
        self.experiment["recipe"]["solids"][0]["role"] = "other"
        with self.assertRaisesRegex(ValueError, "cartridge 1"):
            runner.settings(self.experiment)
