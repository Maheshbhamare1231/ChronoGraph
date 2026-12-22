
import unittest
from unittest.mock import patch

from backend.generation.answer_generator import generate_answer


class TestAnswerGenerator(unittest.TestCase):

    def test_answer_with_evidence(self):
        sample = {
            "results": [
                {
                    "event_id": "SLACK-001",
                    "actor": "Maya Patel",
                    "timestamp": "2023-05-01T09:00:00Z",
                    "source": "slack",
                    "description": "Started migration from AWS to GCP."
                },
                {
                    "event_id": "GITHUB-002",
                    "actor": "Arjun Mehta",
                    "timestamp": "2023-05-05T13:20:00Z",
                    "source": "github",
                    "description": "Replaced AWS S3 with GCP storage."
                }
            ]
        }

        result = generate_answer(
            "What happened during migration?",
            sample
        )

        self.assertEqual(result["total_evidence"], 2)
        self.assertEqual(result["confidence"], "EVIDENCE_AVAILABLE")
        self.assertEqual(len(result["sources"]), 2)
        self.assertIn("Maya Patel", result["answer"])

    def test_answer_without_evidence(self):
        result = generate_answer(
            "Who approved the budget?",
            {"results": []}
        )

        self.assertEqual(result["total_evidence"], 0)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["confidence"], "LOW")
        self.assertEqual(result["generation_method"], "none")

    def test_empty_question(self):
        with self.assertRaises(ValueError):
            generate_answer("", {"results": []})

    def test_invalid_retrieval_result(self):
        with self.assertRaises(ValueError):
            generate_answer("Test question", [])

    def test_events_without_descriptions(self):
        result = generate_answer(
            "Test question",
            {
                "results": [
                    {
                        "event_id": "SLACK-001",
                        "description": ""
                    }
                ]
            }
        )

        self.assertEqual(result["total_evidence"], 0)
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["confidence"], "LOW")
        self.assertEqual(result["generation_method"], "none")

    @patch(
        "backend.generation.answer_generator.generate_gemini_answer"
    )
    def test_gemini_success(self, mock_gemini):
        mock_gemini.return_value = (
            "Priya prepared GCP infrastructure [SLACK-001]."
        )

        sample = {
            "results": [
                {
                    "event_id": "SLACK-001",
                    "actor": "Priya Shah",
                    "timestamp": "2023-05-02",
                    "source": "slack",
                    "description": (
                        "Priya started preparing GCP infrastructure."
                    )
                }
            ]
        }

        result = generate_answer(
            "What did Priya do?",
            sample
        )

        self.assertEqual(result["generation_method"], "gemini")
        self.assertIn("Priya prepared GCP", result["answer"])
        self.assertEqual(result["total_evidence"], 1)
        mock_gemini.assert_called_once()

    @patch(
        "backend.generation.answer_generator.generate_gemini_answer"
    )
    def test_gemini_failure_fallback(self, mock_gemini):
        mock_gemini.side_effect = RuntimeError(
            "Simulated Gemini failure"
        )

        sample = {
            "results": [
                {
                    "event_id": "SLACK-001",
                    "actor": "Priya Shah",
                    "timestamp": "2023-05-02",
                    "source": "slack",
                    "description": (
                        "Priya started preparing GCP infrastructure."
                    )
                }
            ]
        }

        result = generate_answer(
            "What did Priya do?",
            sample
        )

        self.assertEqual(
            result["generation_method"],
            "deterministic_fallback"
        )
        self.assertIn("Priya Shah", result["answer"])
        self.assertEqual(result["total_evidence"], 1)
        mock_gemini.assert_called_once()


if __name__ == "__main__":
    unittest.main()
