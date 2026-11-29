import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from inkling_gdk_fixtures import Fixture
from inkling_gdk_harness import expected_responder, grade


def turn(messages, calls=()):
    choice = {"finish_reason": "tool_calls" if calls else "stop",
              "message": {"tool_calls": [{"id": name} for name in calls]}}
    return {"request": {"messages": messages}, "response": {"choices": [choice]}, "latencyMs": 0}


class EvidenceUseTests(unittest.TestCase):
    def test_yarn_search_highlights_are_display_markup(self):
        answer = "CARGO-A12"
        # The real reference appears in the snippet. The lookalike exists only in metadata.
        payload = {"results": [{"id": "CARGO-Z99", "snippets": [{"text": "Reference [CARGO]-A12."}]}]}
        read = {"role": "tool", "tool_call_id": "search-1", "content": json.dumps(payload)}
        receipt = {"answer": answer, "toolCalls": [{"id": "search-1", "name": "search", "ok": True},
                                                    {"id": "get-1", "name": "get_conversation", "ok": True}]}
        turns = [turn([], ["search-1"]), turn([read], ["get-1"]), turn([read])]
        result = grade("yarn", receipt, turns, Fixture([], (answer,)))
        self.assertTrue(result["passed"])
        self.assertEqual(result["calls_after_evidence"], 1)
        receipt["answer"] = "CARGO-Z99"
        self.assertFalse(grade("yarn", receipt, turns, Fixture([], ("CARGO-Z99",)))["passed"])

    def test_parallel_calls_are_proposed_before_results(self):
        calls = (("overview", {}), ("plan", {"platform": "linux"}))
        offered = [{"type": "function", "function": {"name": name}} for name, _ in calls]
        request = {"messages": [], "tools": offered}
        serial = expected_responder(Fixture([], ("ok",), calls))(request)
        parallel = expected_responder(Fixture([], ("ok",), calls, parallel=True))(request)
        self.assertEqual(len(serial["tool_calls"]), 1)
        self.assertEqual(len(parallel["tool_calls"]), 2)
        ids = [call["id"] for call in parallel["tool_calls"]]
        receipt = {"answer": "ok", "toolCalls": [
            {"id": call_id, "name": name, "ok": True} for call_id, (name, _) in zip(ids, calls)
        ]}
        outputs = [{"role": "tool", "tool_call_id": call_id, "content": "ok"} for call_id in ids]
        result = grade("bitagent", receipt, [turn([], ids), turn(outputs)], Fixture([], ("ok",)))
        self.assertTrue(result["passed"])
        self.assertEqual(result["calls_after_evidence"], 0)


if __name__ == "__main__":
    unittest.main()
