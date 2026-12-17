
import json
from pathlib import Path


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "processed" / "unified_events.json"
ENTITIES_FILE = BASE_DIR / "data" / "processed" / "entities.json"
OUTPUT_FILE = BASE_DIR / "data" / "processed" / "relationships.json"


def load_json(file_path):
    """Load and validate a JSON file."""

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def create_relationship(
    relationships,
    source_id,
    relationship_type,
    target_id,
    event,
):
    """Create a relationship with temporal evidence."""

    relationship = {
        "relationship_id": f"REL-{len(relationships) + 1:03d}",
        "source_entity_id": source_id,
        "relationship_type": relationship_type,
        "target_entity_id": target_id,
        "event_id": event["event_id"],
        "timestamp": event["timestamp"],
        "source": event["source"],
        "evidence": event["description"],
    }

    relationships.append(relationship)


def extract_relationships(events, entities):
    """Extract relationships supported by source events."""

    relationships = []

    entity_ids = {
        entity["entity_id"]
        for entity in entities
    }

    for event in events:

        actor = event.get("actor")
        project = event.get("project")
        original = event.get("original_data", {})

        # Create entity IDs
        person_id = None
        project_id = None

        if actor:
            person_id = (
                "PERSON:" + actor.lower().replace(" ", "_")
            )

        if project:
            project_id = (
                "PROJECT:" + project.lower().replace(" ", "_")
            )

        # 1. Person participated in project
        if (
            person_id in entity_ids
            and project_id in entity_ids
        ):
            create_relationship(
                relationships,
                person_id,
                "PARTICIPATED_IN",
                project_id,
                event,
            )

        # 2. Person's event references Jira tickets
        ticket_ids = set(event.get("related_ticket_ids", []))

        if event.get("ticket_id"):
            ticket_ids.add(event["ticket_id"])

        for ticket_id in sorted(ticket_ids):

            ticket_entity_id = "TICKET:" + ticket_id

            if (
                person_id in entity_ids
                and ticket_entity_id in entity_ids
            ):
                create_relationship(
                    relationships,
                    person_id,
                    "REFERENCED_TICKET",
                    ticket_entity_id,
                    event,
                )

        # 3. Jira project contains ticket
        if event.get("source") == "jira":

            ticket_id = event.get("ticket_id")
            ticket_entity_id = (
                "TICKET:" + ticket_id if ticket_id else None
            )

            if (
                project_id in entity_ids
                and ticket_entity_id in entity_ids
            ):
                create_relationship(
                    relationships,
                    project_id,
                    "CONTAINS_TICKET",
                    ticket_entity_id,
                    event,
                )

            # 4. Jira assignee assigned to ticket
            assignee = original.get("assignee") or actor

            if assignee and ticket_id:
                assignee_id = (
                    "PERSON:" + assignee.lower().replace(" ", "_")
                )

                if (
                    assignee_id in entity_ids
                    and ticket_entity_id in entity_ids
                ):
                    create_relationship(
                        relationships,
                        assignee_id,
                        "ASSIGNED_TO",
                        ticket_entity_id,
                        event,
                    )

        # 5. GitHub contributor committed to repository
        if event.get("source") == "github":

            author = original.get("author") or actor
            repository = original.get("repository")

            if author and repository:

                author_id = (
                    "PERSON:" + author.lower().replace(" ", "_")
                )

                repository_id = (
                    "REPO:" + repository.lower()
                )

                if (
                    author_id in entity_ids
                    and repository_id in entity_ids
                ):
                    create_relationship(
                        relationships,
                        author_id,
                        "COMMITTED_TO",
                        repository_id,
                        event,
                    )

    return relationships


def validate_relationships(relationships, entities, events):
    """Check that every relationship is valid and traceable."""

    entity_ids = {
        entity["entity_id"]
        for entity in entities
    }

    event_ids = {
        event["event_id"]
        for event in events
    }

    relationship_ids = set()

    for relationship in relationships:

        relationship_id = relationship["relationship_id"]

        if relationship_id in relationship_ids:
            raise ValueError(
                f"Duplicate relationship ID: {relationship_id}"
            )

        relationship_ids.add(relationship_id)

        if relationship["source_entity_id"] not in entity_ids:
            raise ValueError(
                f"Unknown source entity: {relationship['source_entity_id']}"
            )

        if relationship["target_entity_id"] not in entity_ids:
            raise ValueError(
                f"Unknown target entity: {relationship['target_entity_id']}"
            )

        if relationship["event_id"] not in event_ids:
            raise ValueError(
                f"Unknown source event: {relationship['event_id']}"
            )

        if not relationship["timestamp"]:
            raise ValueError("Missing relationship timestamp.")

        if not relationship["evidence"]:
            raise ValueError("Missing relationship evidence.")

    return True


def main():

    print("Starting ChronoGraph Relationship Extraction...")

    events = load_json(INPUT_FILE)
    entities = load_json(ENTITIES_FILE)

    relationships = extract_relationships(events, entities)

    validate_relationships(
        relationships,
        entities,
        events,
    )

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(
            relationships,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\n========== RELATIONSHIP EXTRACTION SUMMARY ==========")

    print(f"Events processed: {len(events)}")
    print(f"Entities available: {len(entities)}")
    print(f"Relationships extracted: {len(relationships)}")

    relationship_counts = {}

    for relationship in relationships:
        relation_type = relationship["relationship_type"]

        relationship_counts[relation_type] = (
            relationship_counts.get(relation_type, 0) + 1
        )

    for relation_type, count in sorted(relationship_counts.items()):
        print(f"{relation_type}: {count}")

    print("\nRelationship validation: PASSED")
    print(f"Output saved to: {OUTPUT_FILE}")

    print("\nDAY 4 RELATIONSHIP EXTRACTION SUCCESSFUL!")


if __name__ == "__main__":
    main()
