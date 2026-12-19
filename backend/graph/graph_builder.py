
import json
from datetime import datetime, timezone
from pathlib import Path

import networkx as nx


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENTITIES_FILE = PROJECT_ROOT / "data" / "processed" / "entities.json"
RELATIONSHIPS_FILE = PROJECT_ROOT / "data" / "processed" / "relationships.json"
OUTPUT_FILE = PROJECT_ROOT / "data" / "processed" / "temporal_graph.json"


def load_json_file(file_path):
    """Load and return JSON data."""
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def validate_timestamp(timestamp):
    """Check whether a timestamp is valid ISO 8601."""
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        return True
    except (ValueError, AttributeError):
        return False


def build_graph(entities, relationships):
    """Build a temporal directed multigraph."""

    graph = nx.MultiDiGraph(name="ChronoGraph Temporal Knowledge Graph")

    # Add entity nodes
    for entity in entities:
        entity_id = entity["entity_id"]

        if entity_id in graph:
            raise ValueError(f"Duplicate entity ID: {entity_id}")

        graph.add_node(
            entity_id,
            name=entity["name"],
            entity_type=entity["type"]
        )

    # Add temporal relationship edges
    relationship_ids = set()

    for relationship in relationships:
        relationship_id = relationship["relationship_id"]
        source_id = relationship["source_entity_id"]
        target_id = relationship["target_entity_id"]
        timestamp = relationship["timestamp"]

        if relationship_id in relationship_ids:
            raise ValueError(
                f"Duplicate relationship ID: {relationship_id}"
            )

        relationship_ids.add(relationship_id)

        if source_id not in graph:
            raise ValueError(f"Source entity missing: {source_id}")

        if target_id not in graph:
            raise ValueError(f"Target entity missing: {target_id}")

        if not validate_timestamp(timestamp):
            raise ValueError(
                f"Invalid timestamp in {relationship_id}: {timestamp}"
            )

        graph.add_edge(
            source_id,
            target_id,
            key=relationship_id,
            relationship_id=relationship_id,
            relationship_type=relationship["relationship_type"],
            event_id=relationship["event_id"],
            timestamp=timestamp,
            source=relationship["source"],
            evidence=relationship["evidence"]
        )

    return graph


def validate_graph(graph, entities, relationships):
    """Validate graph nodes, edges and temporal properties."""

    expected_nodes = len(entities)
    expected_edges = len(relationships)

    if graph.number_of_nodes() != expected_nodes:
        raise ValueError("Node count validation failed.")

    if graph.number_of_edges() != expected_edges:
        raise ValueError("Edge count validation failed.")

    for source, target, key, attributes in graph.edges(
        keys=True, data=True
    ):
        if not key:
            raise ValueError("Relationship ID is missing.")

        required_fields = [
            "relationship_type",
            "event_id",
            "timestamp",
            "source",
            "evidence"
        ]

        for field in required_fields:
            if not attributes.get(field):
                raise ValueError(
                    f"Missing {field} in relationship {key}"
                )

        if not validate_timestamp(attributes["timestamp"]):
            raise ValueError(
                f"Invalid timestamp in relationship {key}"
            )

    return True


def save_graph(graph, output_file):
    """Save graph nodes and edges as JSON."""

    graph_data = {
        "graph_name": "ChronoGraph Temporal Knowledge Graph",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "directed": True,
        "multigraph": True,
        "statistics": {
            "total_nodes": graph.number_of_nodes(),
            "total_edges": graph.number_of_edges()
        },
        "nodes": [],
        "relationships": []
    }

    for node_id, attributes in graph.nodes(data=True):
        graph_data["nodes"].append({
            "entity_id": node_id,
            **attributes
        })

    for source, target, key, attributes in graph.edges(
        keys=True, data=True
    ):
        graph_data["relationships"].append({
            "source_entity_id": source,
            "target_entity_id": target,
            **attributes
        })

    output_file.parent.mkdir(parents=True, exist_ok=True)

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(graph_data, file, indent=4, ensure_ascii=False)

    print(f"Graph saved to: {output_file}")


def main():
    print("Starting ChronoGraph Graph Construction...\n")

    entities = load_json_file(ENTITIES_FILE)
    relationships = load_json_file(RELATIONSHIPS_FILE)

    graph = build_graph(entities, relationships)

    validate_graph(graph, entities, relationships)

    save_graph(graph, OUTPUT_FILE)

    print("\n========== GRAPH CONSTRUCTION SUMMARY ==========")
    print(f"Entities loaded: {len(entities)}")
    print(f"Relationships loaded: {len(relationships)}")
    print(f"Graph nodes: {graph.number_of_nodes()}")
    print(f"Graph edges: {graph.number_of_edges()}")
    print(f"Graph type: {type(graph).__name__}")
    print("Graph validation: PASSED")

    print("\nDAY 5 GRAPH CONSTRUCTION SUCCESSFUL!")


if __name__ == "__main__":
    main()
