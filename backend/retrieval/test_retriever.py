
from backend.retrieval.retriever import retrieve_events


def run_test(name, question, **filters):
    print(f"\n========== {name} ==========")

    result = retrieve_events(
        question=question,
        **filters
    )

    print("Question:", result["question"])
    print("Total matches:", result["total_matches"])
    print("Returned results:", result["returned_results"])

    for item in result["results"]:
        print(
            f"\nEvent: {item['event_id']}"
            f"\nDate: {item['timestamp']}"
            f"\nSource: {item['source']}"
            f"\nActor: {item['actor']}"
            f"\nScore: {item['relevance_score']}"
            f"\nMatched keywords: {item['matched_keywords']}"
            f"\nEvidence: {item['evidence']}"
        )

    return result


if __name__ == "__main__":

    # Test 1: General migration search
    test_1 = run_test(
        "TEST 1 - AWS TO GCP MIGRATION",
        "AWS GCP migration"
    )

    # Test 2: Person-specific search
    test_2 = run_test(
        "TEST 2 - PRIYA INFRASTRUCTURE",
        "Priya infrastructure GCP"
    )

    # Test 3: Date-filtered search
    test_3 = run_test(
        "TEST 3 - MAY 1 TO MAY 3",
        "migration AWS GCP",
        start_date="2023-05-01",
        end_date="2023-05-03"
    )

    # Test 4: Source-filtered search
    test_4 = run_test(
        "TEST 4 - SLACK ONLY",
        "migration AWS GCP",
        source="slack"
    )

    # Test 5: Top-K result limit
    test_5 = run_test(
        "TEST 5 - TOP 3 RESULTS",
        "AWS GCP migration",
        top_k=3
    )

    # Test 6: Invalid empty question
    print("\n========== TEST 6 - EMPTY QUESTION ==========")

    try:
        retrieve_events("")
        raise AssertionError("Empty question should have raised ValueError.")
    except ValueError:
        print("Empty question correctly rejected.")

    # Assertions
    assert test_1["total_matches"] > 0
    assert test_2["total_matches"] > 0
    assert test_3["total_matches"] > 0
    assert test_4["total_matches"] > 0

    assert all(
        item["source"] == "slack"
        for item in test_4["results"]
    )

    assert test_5["returned_results"] == 3
    assert len(test_5["results"]) == 3

    # Results must be ordered by relevance score.
    scores = [
        item["relevance_score"]
        for item in test_1["results"]
    ]

    assert scores == sorted(scores, reverse=True)

    print("\nALL RETRIEVAL TESTS PASSED!")
