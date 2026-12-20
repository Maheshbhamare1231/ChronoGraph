
from backend.retrieval.graph_retriever import retrieve_graph_events


def test_graph_retrieval_basic():
    result = retrieve_graph_events(
        "Priya GCP infrastructure",
        top_k=10
    )

    assert result["retrieval_type"] == "KEYWORD_PLUS_GRAPH_EXPANSION"
    assert result["total_matches"] > 0
    assert len(result["results"]) <= 10


def test_graph_expansion_discovers_events():
    result = retrieve_graph_events(
        "Priya GCP infrastructure",
        top_k=20
    )

    graph_only = [
        event for event in result["results"]
        if event["retrieval_origin"] == "GRAPH_EXPANDED"
    ]

    assert len(graph_only) > 0


def test_graph_date_and_source_filters():
    result = retrieve_graph_events(
        "Priya GCP infrastructure",
        start_date="2023-05-01",
        end_date="2023-05-03",
        source="slack",
        top_k=20
    )

    for event in result["results"]:
        assert event["source"] == "slack"
        assert "2023-05-01" <= event["timestamp"][:10] <= "2023-05-03"


def test_graph_expansion_statistics():
    result = retrieve_graph_events(
        "Priya GCP infrastructure",
        top_k=20
    )

    stats = result["graph_expansion"]

    assert stats["discovered_entities"] > 0
    assert stats["candidate_events"] > 0


def test_invalid_empty_question():
    try:
        retrieve_graph_events("")
    except ValueError:
        return

    raise AssertionError("Empty question should raise ValueError")


if __name__ == "__main__":
    tests = [
        test_graph_retrieval_basic,
        test_graph_expansion_discovers_events,
        test_graph_date_and_source_filters,
        test_graph_expansion_statistics,
        test_invalid_empty_question,
    ]

    for test in tests:
        test()
        print(f"PASSED: {test.__name__}")

    print("\nALL GRAPH RETRIEVAL TESTS PASSED!")
