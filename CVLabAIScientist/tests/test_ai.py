import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from cvlab_ai.analysis import analyse_data
from cvlab_ai.proposals import propose_experiment
from cvlab_ai.validation import validate_experiment

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "CVLabUIBackend/backend/data/aisuggestions"


class ScientistTests(unittest.TestCase):
    def test_recipe(self):
        demo = json.loads((ROOT / "docs/examples/demo-solution.json").read_text())
        self.assertEqual(validate_experiment(demo), [])
        demo["experiment_mode"] = "unsupported"
        self.assertTrue(validate_experiment(demo))

    @patch("cvlab_ai.proposals.make_client")
    def test_proposal(self, client):
        create = client.return_value.chat.completions.create
        create.return_value.choices = [unittest.mock.Mock()]
        create.return_value.choices[0].message.content = '```json\n{"id": 1}\n```'
        proposal = propose_experiment(
            "Demo query", TEMPLATES / "context_template_prompt_simplified.json", "mini"
        )
        self.assertEqual(proposal, {"id": 1})
        self.assertEqual(create.call_args.kwargs["messages"][1]["content"], "Demo query")

    @patch("cvlab_ai.analysis.make_client", return_value=None)
    def test_offline_report(self, client):
        with TemporaryDirectory() as tmp:
            data = Path(tmp)
            report = analyse_data(
                {},
                {"is_simulated": True},
                {"data": data},
                "mini",
                TEMPLATES / "context_template_analysis.json",
            )
            self.assertEqual(json.loads((data / "report_raw_data.json").read_text()), report)
            self.assertTrue(report["missing_data"])
