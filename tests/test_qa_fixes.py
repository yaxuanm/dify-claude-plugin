"""Offline tests for the QA fixes and for how they work together with the credential guards."""
import io
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import dify_server
import doctor
import validate_dsl


class Pipe(io.StringIO):
    def isatty(self):
        return False


class QaFixes(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_pasted_addresses(self):
        for given, want in (("localhost", "http://localhost"), ("http://localhost/install", "http://localhost"),
                            ("https://cloud.dify.ai/app/x/workflow", "https://cloud.dify.ai"),
                            ("cloud.dify.ai", "https://cloud.dify.ai"), ("not a url", "")):
            self.assertEqual(dify_server.norm_server(given), want)

    def test_secret_patterns(self):
        def hit(text):
            return any(p.search(text) for p in validate_dsl.SECRET_PATTERNS)
        for name in ("risk-assessment-and-recommendation", "task-classification-and-routing"):
            self.assertFalse(hit(name))
        self.assertTrue(hit("sk-" + "a1B2" * 6))
        self.assertTrue(hit("app-" + "a1B2" * 6))

    def test_env_token_is_proved_by_listing_workspaces(self):
        for found, name in (([{"id": "A", "name": "one"}], "one"), ([{"id": "A"}, {"id": "B"}], None)):
            report = dict(server="https://cloud.dify.ai", detect={"env_token": True}, signed_in=False, problems=[], models={}, workspace=None)
            with patch.object(doctor, "query", return_value=({"data": found}, None)) as query, \
                 patch.object(doctor, "py", return_value=({"complete": True, "active_count": 1}, None)):
                doctor.check_workspace(report, "difyctl", None, None)
            self.assertEqual(query.call_args[0][0][1], "get")
            self.assertTrue(report["signed_in"])
            self.assertEqual((report["workspace"] or {}).get("name"), name)


class NoModelAndTemplateVersion(unittest.TestCase):
    """Fixes from an external tester's run on v0.8.1."""

    def report(self, signed_in, count):
        r = {"signed_in": signed_in, "models": {"active_count": count}, "problems": [], "notes": []}
        doctor.note_no_model(r)
        return r

    def test_no_llm_is_a_note_not_a_problem(self):
        r = self.report(True, 0)
        self.assertEqual(r["problems"], [])
        self.assertEqual(len(r["notes"]), 1)
        self.assertIn("without model nodes run", r["notes"][0])

    def test_no_note_with_models_or_when_unknown(self):
        for signed_in, count in ((True, 3), (True, None), (False, 0)):
            self.assertEqual(self.report(signed_in, count)["notes"], [])

    def test_templates_use_the_current_dsl_version(self):
        for path in sorted((ROOT / "skills/new-app/templates").glob("*.yml")):
            self.assertIn("\nversion: 0.7.0\n", path.read_text(encoding="utf-8"), path.name)


if __name__ == "__main__":
    unittest.main()
