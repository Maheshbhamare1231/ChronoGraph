
import unittest

from backend.retrieval.graph_retriever import retrieve_graph_events


class TestGraphRetriever(unittest.TestCase):

    def test_chronological_sorting(self):
        result = retrieve_graph_events(
            "Priya GCP infrastructure",
            top_k=20,
            sort_by="chronological"
        )

        timestamps = [
            event["timestamp"]
            for event in result["results"]
        ]

        self.assertEqual(timestamps, sorted(timestamps))

    def test_graph_retrieval_basic(self):
        result = retrieve_graph_events(
            "Priya GCP infrastructure",
            top_k=10
        )

        self.assertEqual(
            result["retrieval_type"],
            "KEYWORD_PLUS_GRAPH_EXPANSION"
        )
        self.assertGreater(result["total_matches"], 0)
        self.assertLessEqual(len(result["results"]), 10)

    def test_graph_expansion_discovers_events(self):
        result = retrieve_graph_events(
            "Priya GCP infrastructure",
            top_k=20
        )

        graph_only = [
            event for event in result["results"]
            if event["retrieval_origin"] == "GRAPH_EXPANDED"
        ]

        self.assertGreater(len(graph_only), 0)

    def test_graph_date_and_source_filters(self):
        result = retrieve_graph_events(
            "Priya GCP infrastructure",
            start_date="2023-05-01",
            end_date="2023-05-03",
            source="slack",
            top_k=20
        )

        for event in result["results"]:
            self.assertEqual(event["source"], "slack")
            self.assertTrue(
                "2023-05-01" <= event["timestamp"][:10] <= "2023-05-03"
            )

    def test_graph_expansion_statistics(self):
        result = retrieve_graph_events(
            "Priya GCP infrastructure",
            top_k=20
        )

        stats = result["graph_expansion"]

        self.assertGreater(stats["discovered_entities"], 0)
        self.assertGreater(stats["candidate_events"], 0)

    def test_invalid_max_hops(self):
        with self.assertRaises(ValueError):
            retrieve_graph_events(
                "Priya GCP",
                max_hops=-1
            )

    def test_invalid_sort_by(self):
        with self.assertRaises(ValueError):
            retrieve_graph_events(
                "Priya GCP",
                sort_by="invalid"
            )

    def test_invalid_empty_question(self):
        with self.assertRaises(ValueError):
            retrieve_graph_events("")


if __name__ == "__main__":
    unittest.main()
