
import unittest

from backend.retrieval.retriever import retrieve_events


class TestRetriever(unittest.TestCase):

    def test_general_migration_search(self):
        result = retrieve_events("AWS GCP migration")
        self.assertGreater(result["total_matches"], 0)

    def test_person_specific_search(self):
        result = retrieve_events("Priya infrastructure GCP")
        self.assertGreater(result["total_matches"], 0)

    def test_date_filter(self):
        result = retrieve_events(
            "migration AWS GCP",
            start_date="2023-05-01",
            end_date="2023-05-03"
        )

        self.assertGreater(result["total_matches"], 0)

        for item in result["results"]:
            self.assertTrue(
                "2023-05-01" <= item["timestamp"][:10] <= "2023-05-03"
            )

    def test_source_filter(self):
        result = retrieve_events(
            "migration AWS GCP",
            source="slack"
        )

        self.assertGreater(result["total_matches"], 0)

        for item in result["results"]:
            self.assertEqual(item["source"], "slack")

    def test_top_k_limit(self):
        result = retrieve_events(
            "AWS GCP migration",
            top_k=3
        )

        self.assertEqual(result["returned_results"], 3)
        self.assertEqual(len(result["results"]), 3)

    def test_empty_question(self):
        with self.assertRaises(ValueError):
            retrieve_events("")


if __name__ == "__main__":
    unittest.main()
