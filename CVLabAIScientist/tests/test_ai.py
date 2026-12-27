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

    @patch("cvlab_ai.proposals.make_client")
    def test_references_are_user_data_only(self, client):
        create = client.return_value.chat.completions.create
        create.return_value.choices = [unittest.mock.Mock()]
        create.return_value.choices[0].message.content = '{"id": 1}'
        propose_experiment("Demo", TEMPLATES / "context_template_prompt_simplified.json",
                           "mini", "Sample 42")
        messages = create.call_args.kwargs["messages"]
        self.assertTrue(all("Sample 42" not in m["content"] for m in messages if m["role"] == "system"))
        self.assertEqual(messages[-2]["role"], "user")
        self.assertEqual(json.loads(messages[-2]["content"])["reference"], "Sample 42")
        self.assertEqual(messages[-1]["content"], "Demo")

    @patch("cvlab_ai.proposals.make_client")
    def test_followup(self, client):
        create = client.return_value.chat.completions.create
        create.return_value.choices = [unittest.mock.Mock()]
        create.return_value.choices[0].message.content = '{"id": 2}'
        history = [{"role": "user", "text": "Initial request"},
                   {"role": "ai", "text": "Draft", "experiment": {"id": 1}}]
        propose_experiment("Update", TEMPLATES / "context_template_prompt_simplified.json",
                           "mini", history=history)
        turns = create.call_args.kwargs["messages"][-3:]
        self.assertEqual([m["role"] for m in turns], ["user", "assistant", "user"])
        self.assertIn('"id": 1', turns[1]["content"])
        self.assertEqual(turns[2]["content"], "Update")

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
