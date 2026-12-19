
import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]

GRAPH_FILE = PROJECT_ROOT / "data" / "processed" / "temporal_graph.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "temporal_query_results.json"


def parse_timestamp(value):
    """Convert ISO timestamp into a timezone-aware datetime."""
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)

    return timestamp.astimezone(timezone.utc)


def load_graph():
    """Load the saved temporal graph."""
    if not GRAPH_FILE.exists():
        raise FileNotFoundError(f"Graph file not found: {GRAPH_FILE}")

    with open(GRAPH_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def query_relationships(
    graph_data,
    start_date,
    end_date,
    entity_id=None,
    relationship_type=None
):
    """Find relationships within a date range."""

    start = parse_timestamp(start_date)
    end = parse_timestamp(end_date)

    if start > end:
        raise ValueError("Start date must be before end date.")

    results = []

    for relationship in graph_data["relationships"]:
        timestamp = parse_timestamp(relationship["timestamp"])

        # Date range filter
        if not start <= timestamp <= end:
            continue

        # Optional entity filter
        if entity_id:
            if (
                relationship["source_entity_id"] != entity_id
                and relationship["target_entity_id"] != entity_id
            ):
                continue

        # Optional relationship type filter
        if relationship_type:
            if relationship["relationship_type"] != relationship_type:
                continue

        results.append(relationship)

    results.sort(key=lambda item: parse_timestamp(item["timestamp"]))

    return results


def save_results(results):
    """Save query results to JSON."""

    output = {
        "query_type": "TEMPORAL_RELATIONSHIP_QUERY",
        "total_results": len(results),
        "relationships": results
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4, ensure_ascii=False)

    print(f"Results saved to: {OUTPUT_FILE}")


def main():
    print("Starting ChronoGraph Temporal Query Engine...\n")

    graph_data = load_graph()

    # Example query: all relationships during May 2023
    results = query_relationships(
        graph_data=graph_data,
        start_date="2023-05-01T00:00:00Z",
        end_date="2023-05-31T23:59:59Z"
    )

    save_results(results)

    print("\n========== TEMPORAL QUERY SUMMARY ==========")
    print(f"Graph relationships: {len(graph_data['relationships'])}")
    print(f"Matching relationships: {len(results)}")

    if results:
        print(f"First matching event: {results[0]['event_id']}")
        print(f"Last matching event: {results[-1]['event_id']}")

    print("\nDAY 5 TEMPORAL QUERY SUCCESSFUL!")


if __name__ == "__main__":
    main()
