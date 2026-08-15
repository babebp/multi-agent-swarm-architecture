import unittest

from handoff import parse_decision


class HandoffTests(unittest.TestCase):
    def test_parses_a_valid_handoff(self):
        decision = parse_decision('{"summary":"design is ready","artifact":"API contract","handoff_to":"coder","confidence":0.9}', "architect")
        self.assertEqual(decision.handoff_to, "coder")
        self.assertEqual(decision.confidence, 0.9)

    def test_fenced_json_is_supported(self):
        decision = parse_decision('```json\n{"summary":"review","artifact":"tests","handoff_to":"finish","confidence":0.8}\n```', "reviewer")
        self.assertEqual(decision.handoff_to, "finish")

    def test_malformed_output_uses_safe_default_handoff(self):
        decision = parse_decision("research notes", "researcher")
        self.assertEqual(decision.handoff_to, "architect")
        self.assertEqual(decision.confidence, 0)


if __name__ == "__main__":
    unittest.main()
