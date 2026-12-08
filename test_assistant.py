import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from assistant import Gemini, ModelError, Policy, PolicyAnswer, Scope, ask
from review import ReviewQueue


class PolicyWorkflowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.queue = ReviewQueue(Path(directory.name) / "review.sqlite3")
        self.policy = Policy(Path(__file__).with_name("policy.md"))
        self.model = Mock(spec=Gemini)
        self.model.classify.return_value = Scope(status="in_scope")

    def test_answer_cites_retrieved_clause(self):
        self.model.answer.return_value = PolicyAnswer(
            status="answered", answer="INR 5,000", clause_ids=["P01"]
        )
        result = ask("What is the collision deductible?", self.policy, self.model, self.queue)
        self.assertEqual(result, "INR 5,000\nSources: [P01]")
        self.assertEqual(self.queue.pending(), [])

    def test_unknown_insurance_question_can_be_resolved(self):
        self.model.answer.return_value = PolicyAnswer(
            status="insufficient_evidence", answer="", clause_ids=[]
        )
        result = ask("Does the policy cover flood damage?", self.policy, self.model, self.queue)
        self.assertEqual(result, "Sent for human review. Request #1.")
        self.assertEqual(self.model.answer.call_args.args[1], self.policy.clauses)
        self.assertEqual(self.queue.pending()[0]["reason"], "insufficient_evidence")
        self.assertTrue(self.queue.resolve(1, "Confirm flood coverage with the insurer."))
        self.assertEqual(self.queue.get(1)["reply"], "Confirm flood coverage with the insurer.")
        self.assertEqual(self.queue.get(1)["status"], "resolved")
        self.assertFalse(self.queue.resolve(1, "Duplicate resolution"))

    def test_unrelated_question_has_no_output_or_ticket(self):
        self.model.classify.return_value = Scope(status="out_of_scope")
        self.assertIsNone(ask("Write a Java program.", self.policy, self.model, self.queue))
        self.model.answer.assert_not_called()
        self.assertEqual(self.queue.pending(), [])

    def test_model_failure_does_not_create_a_ticket(self):
        self.model.answer.side_effect = ModelError("API timeout")
        with self.assertRaises(ModelError):
            ask("What is the collision deductible?", self.policy, self.model, self.queue)
        self.assertEqual(self.queue.pending(), [])

    def test_missing_citation_is_rejected(self):
        self.model.answer.return_value = PolicyAnswer(
            status="answered", answer="INR 5,000", clause_ids=["P99"]
        )
        with self.assertRaises(ModelError):
            ask("What is the collision deductible?", self.policy, self.model, self.queue)
        self.assertEqual(self.queue.pending(), [])


if __name__ == "__main__":
    unittest.main()
