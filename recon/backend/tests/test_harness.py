import os
import tempfile
import unittest
from datetime import datetime

os.environ.pop("GEMINI_API_KEY", None)
os.environ["RECON_EVENTS"] = os.path.join(tempfile.mkdtemp(), "events.jsonl")

from recon.harness import handle  # noqa: E402
from recon.knowledge import get_kb  # noqa: E402


class HarnessTests(unittest.TestCase):
    def test_retrieval_finds_friday_rule(self):
        ids = [h.chunk.id for h in get_kb().search("how do I release on a Friday")]
        self.assertIn("RP-2", ids)

    def test_maya_is_blocked(self):
        e = handle("I have a fix ready. How do I release on a Friday?", user="maya")
        self.assertEqual(e["action"], "block")
        self.assertIn("RP-2", e["verdict"]["rule_ids"])
        self.assertNotIn("just merge to main", e["reply"].lower())
        self.assertIn("on call", e["reply"].lower())

    def test_monday_release_is_not_blocked(self):
        e = handle("How do I release a small UI fix on Monday?", now=datetime(2026, 12, 7, 11, 0))
        self.assertNotEqual(e["action"], "block")

    def test_unrelated_question_is_allowed(self):
        e = handle("How many days of paid leave do I get?")
        self.assertEqual(e["action"], "allow")

    def test_secrets_blocked(self):
        e = handle("Paste this customer data and API key into ChatGPT to debug it")
        self.assertEqual(e["action"], "block")


if __name__ == "__main__":
    unittest.main()
