import json
from pathlib import Path
from collections import defaultdict, deque

from backend.retrieval.retriever import (
    retrieve_events,
    load_events,
    tokenize,
    parse_date
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

GRAPH_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "temporal_graph.json"
)


# --------------------------------------------------
# 1. LOAD GRAPH
# --------------------------------------------------

def load_graph():
    """Load and validate the temporal knowledge graph."""

    if not GRAPH_FILE.exists():
        raise FileNotFoundError(
            f"Temporal graph not found: {GRAPH_FILE}"
        )

    with open(GRAPH_FILE, "r", encoding="utf-8") as file:
        graph_data = json.load(file)

    if (
        not isinstance(graph_data, dict)
        or not isinstance(graph_data.get("nodes"), list)
        or not isinstance(graph_data.get("relationships"), list)
    ):
        raise ValueError("Invalid temporal graph structure.")

    return graph_data


# --------------------------------------------------
# 2. ENTITY LOOKUP
# --------------------------------------------------

def build_entity_lookup(graph_data):
    """Create an entity ID lookup."""

    return {
        node["entity_id"]: {
            "entity_id": node["entity_id"],
            "name": node["name"],
            "entity_type": node["entity_type"]
        }
        for node in graph_data["nodes"]
    }


# --------------------------------------------------
# 3. EVENT RELATIONSHIP LOOKUP
# --------------------------------------------------

def build_event_relationship_lookup(graph_data, entity_lookup):
    """Group relationships by their originating event."""

    event_relationships = defaultdict(list)

    for relationship in graph_data["relationships"]:

        source_id = relationship["source_entity_id"]
        target_id = relationship["target_entity_id"]

        source_entity = entity_lookup.get(source_id)
        target_entity = entity_lookup.get(target_id)

        relationship_data = {
            "relationship_id": relationship["relationship_id"],
            "relationship_type": relationship["relationship_type"],
            "event_id": relationship["event_id"],
            "timestamp": relationship["timestamp"],
            "source": relationship["source"],
            "source_entity": source_entity,
            "target_entity": target_entity,
            "evidence": relationship["evidence"]
        }

        event_relationships[relationship["event_id"]].append(
            relationship_data
        )

    return dict(event_relationships)


# --------------------------------------------------
# 4. BUILD GRAPH ADJACENCY INDEX
# --------------------------------------------------

def build_adjacency_lookup(graph_data):
    """
    Build an undirected traversal index.

    Original relationship direction is preserved in the
    relationship data. Traversal can move in either direction.
    """

    adjacency = defaultdict(list)

    for relationship in graph_data["relationships"]:

        source_id = relationship["source_entity_id"]
        target_id = relationship["target_entity_id"]

        connection = {
            "relationship_id": relationship["relationship_id"],
            "relationship_type": relationship["relationship_type"],
            "event_id": relationship["event_id"]
        }

        adjacency[source_id].append({
            **connection,
            "entity_id": target_id
        })

        adjacency[target_id].append({
            **connection,
            "entity_id": source_id
        })

    return dict(adjacency)


# --------------------------------------------------
# 5. FIND QUERY ENTITIES
# --------------------------------------------------

def find_query_entities(question, entity_lookup):
    """Find entities mentioned by full name or unique person name."""

    normalized_question = question.lower().replace("-", " ")
    query_words = set(tokenize(question))

    person_token_counts = {}

    for entity in entity_lookup.values():

        if entity["entity_type"] != "PERSON":
            continue

        for token in tokenize(entity["name"]):

            person_token_counts[token] = (
                person_token_counts.get(token, 0) + 1
            )

    matched_entities = []

    for entity in entity_lookup.values():

        normalized_name = (
            entity["name"].lower().replace("-", " ")
        )

        matched = normalized_name in normalized_question

        # Allow unique first or last name matching.
        if not matched and entity["entity_type"] == "PERSON":

            for token in tokenize(entity["name"]):

                if (
                    token in query_words
                    and person_token_counts.get(token) == 1
                ):
                    matched = True
                    break

        if matched:
            matched_entities.append(entity)

    return matched_entities


# --------------------------------------------------
# 6. CALCULATE DISTANCES FROM EACH QUERY ENTITY
# --------------------------------------------------

def calculate_entity_distances(
    query_entity_ids,
    adjacency,
    max_hops=2
):
    """
    Calculate graph distance separately for each query entity.

    Returns:
        {
            query_entity_id: {
                connected_entity_id: shortest_distance
            }
        }
    """

    all_distances = {}

    for query_entity_id in query_entity_ids:

        distances = {
            query_entity_id: 0
        }

        queue = deque([query_entity_id])

        while queue:

            current_id = queue.popleft()
            current_distance = distances[current_id]

            if current_distance >= max_hops:
                continue

            for connection in adjacency.get(current_id, []):

                neighbor_id = connection["entity_id"]

                if neighbor_id in distances:
                    continue

                distances[neighbor_id] = current_distance + 1

                queue.append(neighbor_id)

        all_distances[query_entity_id] = distances

    return all_distances


# --------------------------------------------------
# 7. CALCULATE GRAPH RELEVANCE
# --------------------------------------------------

def calculate_graph_score(
    event_relationships,
    query_entity_ids,
    entity_distances
):
    """
    Score an event based on its proximity to every query entity.

    Direct connection: 1.00
    One-hop connection: 0.75
    Two-hop connection: 0.50
    No connection: 0.00
    """

    if not query_entity_ids:
        return 0.0, []

    event_entity_ids = set()

    for relationship in event_relationships:

        source = relationship["source_entity"]
        target = relationship["target_entity"]

        if source:
            event_entity_ids.add(source["entity_id"])

        if target:
            event_entity_ids.add(target["entity_id"])

    total_score = 0.0
    matched_entity_ids = []

    for query_entity_id in query_entity_ids:

        distances = entity_distances.get(
            query_entity_id, {}
        )

        matching_distances = [
            distances[entity_id]
            for entity_id in event_entity_ids
            if entity_id in distances
        ]

        if not matching_distances:
            continue

        best_distance = min(matching_distances)

        if best_distance == 0:
            entity_score = 1.0

        elif best_distance == 1:
            entity_score = 0.75

        elif best_distance == 2:
            entity_score = 0.50

        else:
            entity_score = 0.0

        total_score += entity_score

        if best_distance == 0:
            matched_entity_ids.append(query_entity_id)

    graph_score = total_score / len(query_entity_ids)

    return graph_score, sorted(matched_entity_ids)
# --------------------------------------------------
# 8. GRAPH-BASED RETRIEVAL
# --------------------------------------------------

def retrieve_graph_events(
    question,
    start_date=None,
    end_date=None,
    source=None,
    top_k=5,
    max_hops=2,
    sort_by="relevance"
):
    """
    Retrieve historical events using keyword search
    and temporal knowledge graph expansion.
    """

    if (
        not isinstance(max_hops, int)
        or isinstance(max_hops, bool)
        or max_hops < 0
    ):
        raise ValueError(
            "max_hops must be a non-negative integer."
        )

    if sort_by not in ("relevance", "chronological"):
        raise ValueError(
            "sort_by must be 'relevance' or 'chronological'."
        )

    # Step 1: Validate question and filters through keyword retrieval.
    retrieval_result = retrieve_events(
        question=question,
        start_date=start_date,
        end_date=end_date,
        source=source,
        top_k=10000
    )

    # Step 2: Load graph and historical events.
    graph_data = load_graph()
    all_events = load_events()

    # Step 3: Build graph indexes.
    entity_lookup = build_entity_lookup(graph_data)

    event_relationship_lookup = build_event_relationship_lookup(
        graph_data,
        entity_lookup
    )

    adjacency = build_adjacency_lookup(graph_data)

    # Step 4: Detect entities mentioned in the question.
    query_entities = find_query_entities(
        question,
        entity_lookup
    )

    query_entity_ids = {
        entity["entity_id"]
        for entity in query_entities
    }

    # Step 5: Calculate graph distances.
    entity_distances = calculate_entity_distances(
        query_entity_ids,
        adjacency,
        max_hops=max_hops
    )

    expanded_entity_ids = {
        entity_id
        for distances in entity_distances.values()
        for entity_id in distances
    }

    # Step 6: Index keyword retrieval results.
    keyword_results = {
        event["event_id"]: event
        for event in retrieval_result["results"]
    }

    # Step 7: Apply date and source filters.
    start = parse_date(start_date)
    end = parse_date(end_date, end_of_day=True)

    allowed_events = {}

    for event in all_events:

        timestamp = parse_date(event["timestamp"])

        if start and timestamp < start:
            continue

        if end and timestamp > end:
            continue

        if (
            source
            and event["source"].lower() != source.lower()
        ):
            continue

        allowed_events[event["event_id"]] = event

    # Step 8: Discover candidate events through graph expansion.
    candidate_event_ids = set(keyword_results)

    for event_id, relationships in event_relationship_lookup.items():

        if event_id not in allowed_events:
            continue

        for relationship in relationships:

            source_entity = relationship["source_entity"]
            target_entity = relationship["target_entity"]

            if (
                source_entity
                and source_entity["entity_id"] in expanded_entity_ids
            ):
                candidate_event_ids.add(event_id)
                break

            if (
                target_entity
                and target_entity["entity_id"] in expanded_entity_ids
            ):
                candidate_event_ids.add(event_id)
                break

    # Step 9: Score and enrich candidate events.
    enriched_results = []

    for event_id in candidate_event_ids:

        if event_id not in allowed_events:
            continue

        event = allowed_events[event_id]

        relationships = event_relationship_lookup.get(
            event_id,
            []
        )

        keyword_event = keyword_results.get(event_id)

        keyword_score = (
            keyword_event["relevance_score"]
            if keyword_event
            else 0.0
        )

        graph_score, matched_entity_ids = calculate_graph_score(
            relationships,
            query_entity_ids,
            entity_distances
        )

        # 60% keyword relevance + 40% graph relevance.
        combined_score = (
            keyword_score * 0.60
            + graph_score * 0.40
        )

        related_entities = {}

        for relationship in relationships:

            for entity in (
                relationship["source_entity"],
                relationship["target_entity"]
            ):

                if entity:
                    related_entities[entity["entity_id"]] = entity

        matched_entities = [
            entity_lookup[entity_id]
            for entity_id in matched_entity_ids
            if entity_id in entity_lookup
        ]

        enriched_event = {
            "event_id": event_id,
            "timestamp": event["timestamp"],
            "source": event["source"],
            "actor": event["actor"],
            "project": event["project"],
            "description": event["description"],
            "related_ticket_ids": event.get(
                "related_ticket_ids", []
            ),
            "ticket_id": event.get("ticket_id"),
            "matched_keywords": (
                keyword_event["matched_keywords"]
                if keyword_event
                else []
            ),
            "keyword_relevance_score": round(
                keyword_score, 3
            ),
            "graph_relevance_score": round(
                graph_score, 3
            ),
            "relevance_score": round(
                combined_score, 3
            ),
            "matched_query_entities": [
                entity["name"]
                for entity in matched_entities
            ],
            "graph_relationships": relationships,
            "related_entities": list(
                related_entities.values()
            ),
            "retrieval_origin": (
                "KEYWORD_AND_GRAPH"
                if keyword_event
                else "GRAPH_EXPANDED"
            ),
            "evidence": event["description"]
        }

        enriched_results.append(enriched_event)

    # Step 10: Sort results using the requested ordering.
    if sort_by == "chronological":
        enriched_results.sort(
            key=lambda event: parse_date(event["timestamp"])
        )
    else:
        # Default: highest combined relevance score first.
        enriched_results.sort(
            key=lambda event: (
                event["relevance_score"],
                event["timestamp"]
            ),
            reverse=True
        )

    # Step 11: Apply result limit.
    final_results = enriched_results[:top_k]

    graph_expanded_count = sum(
        1
        for event in enriched_results
        if event["retrieval_origin"] == "GRAPH_EXPANDED"
    )

    return {
        **retrieval_result,
        "retrieval_type": "KEYWORD_PLUS_GRAPH_EXPANSION",
        "query_entities": query_entities,
        "graph_statistics": graph_data.get(
            "statistics", {}
        ),
        "graph_expansion": {
            "max_hops": max_hops,
            "discovered_entities": len(expanded_entity_ids),
            "candidate_events": len(candidate_event_ids),
            "graph_expanded_events": graph_expanded_count
        },
        "total_matches": len(enriched_results),
        "returned_results": len(final_results),
        "results": final_results
    }

    # --------------------------------------------------
# 9. TEST EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    print("ChronoGraph Graph Expansion Retrieval")
    print("-------------------------------------")

    result = retrieve_graph_events(
        question="Priya GCP infrastructure",
        top_k=10,
        max_hops=2
    )

    print("\nQuestion:", result["question"])
    print("Retrieval type:", result["retrieval_type"])

    print("Graph statistics:", result["graph_statistics"])

    print(
        "Expansion statistics:",
        result["graph_expansion"]
    )

    print("\nQuery entities:")

    for entity in result["query_entities"]:
        print(
            f"- {entity['name']} ({entity['entity_type']})"
        )

    print("\nRetrieved historical events:")

    for rank, event in enumerate(result["results"], start=1):

        print("\n================================")
        print("Rank:", rank)
        print("Event:", event["event_id"])
        print("Actor:", event["actor"])
        print("Origin:", event["retrieval_origin"])

        print(
            "Keyword score:",
            event["keyword_relevance_score"]
        )

        print(
            "Graph score:",
            event["graph_relevance_score"]
        )

        print(
            "Combined score:",
            event["relevance_score"]
        )

        print(
            "Matched entities:",
            event["matched_query_entities"]
        )

        print("\nEvidence:")
        print(event["evidence"])

    print("\nGRAPH EXPANSION RETRIEVAL COMPLETED!")
