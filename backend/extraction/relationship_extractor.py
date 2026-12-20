
import json
import re
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "processed" / "unified_events.json"
ENTITIES_FILE = BASE_DIR / "data" / "processed" / "entities.json"
OUTPUT_FILE = BASE_DIR / "data" / "processed" / "relationships.json"


def load_json(file_path):
    """Load JSON data from a file."""

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


def create_relationship(
    relationships,
    source_entity_id,
    relationship_type,
    target_entity_id,
    event,
):
    """Create a relationship with event-level evidence."""

    relationship = {
        "relationship_id": f"REL-{len(relationships) + 1:03d}",
        "source_entity_id": source_entity_id,
        "relationship_type": relationship_type,
        "target_entity_id": target_entity_id,
        "event_id": event["event_id"],
        "timestamp": event["timestamp"],
        "source": event["source"],
        "evidence": event["description"],
    }

    relationships.append(relationship)


def extract_relationships(events, entities):
    """Extract relationships between entities from events."""

    relationships = []

    entity_ids = {
        entity["entity_id"]
        for entity in entities
    }

    # Build entity lookup dictionaries.
    person_lookup = {}
    project_lookup = {}
    ticket_lookup = {}
    repository_lookup = {}
    technology_entities = []

    for entity in entities:

        entity_type = entity.get("type")
        entity_id = entity["entity_id"]
        entity_name = entity["name"]

        if entity_type == "PERSON":
            person_lookup[entity_name.lower()] = entity_id

        elif entity_type == "PROJECT":
            project_lookup[entity_name.lower()] = entity_id

        elif entity_type == "TICKET":
            ticket_lookup[entity_name.upper()] = entity_id

        elif entity_type == "REPOSITORY":
            repository_lookup[entity_name.lower()] = entity_id

        elif entity_type == "TECHNOLOGY":
            technology_entities.append(entity)

    for event in events:

        actor = event.get("actor")
        project = event.get("project")
        description = event.get("description", "")

        original_data = event.get("original_data", {})

        if not isinstance(original_data, dict):
            original_data = {}

        # 1. Person participates in a project event.
        person_id = None

        if actor:
            person_id = person_lookup.get(actor.lower())

        project_id = None

        if project:
            project_id = project_lookup.get(project.lower())

        if person_id and project_id:

            create_relationship(
                relationships,
                person_id,
                "PARTICIPATED_IN",
                project_id,
                event,
            )

        # 2. Person references a ticket.
        related_ticket_ids = event.get("related_ticket_ids", [])

        if event.get("ticket_id"):
            related_ticket_ids = list(related_ticket_ids) + [
                event["ticket_id"]
            ]

        for ticket in set(related_ticket_ids):

            ticket_id = ticket_lookup.get(str(ticket).upper())

            if person_id and ticket_id:

                create_relationship(
                    relationships,
                    person_id,
                    "REFERENCED_TICKET",
                    ticket_id,
                    event,
                )

        # 3. Project contains a Jira ticket.
        if event.get("source") == "jira":

            ticket = event.get("ticket_id")

            if ticket:
                ticket_id = ticket_lookup.get(str(ticket).upper())

                if project_id and ticket_id:

                    create_relationship(
                        relationships,
                        project_id,
                        "CONTAINS_TICKET",
                        ticket_id,
                        event,
                    )

        # 4. Jira ticket is assigned to a person.
        if event.get("source") == "jira":

            assignee = (
                original_data.get("assignee")
                or original_data.get("assigned_to")
            )

            ticket = event.get("ticket_id")

            if assignee and ticket:

                assignee_id = person_lookup.get(
                    str(assignee).lower()
                )

                ticket_id = ticket_lookup.get(
                    str(ticket).upper()
                )

                if assignee_id and ticket_id:

                    create_relationship(
                        relationships,
                        ticket_id,
                        "ASSIGNED_TO",
                        assignee_id,
                        event,
                    )

        # 5. GitHub author commits to a repository.
        if event.get("source") == "github":

            author = (
                original_data.get("author")
                or actor
            )

            repository = (
                original_data.get("repository")
                or original_data.get("repo")
            )

            if author and repository:

                author_id = person_lookup.get(
                    str(author).lower()
                )

                repository_id = repository_lookup.get(
                    str(repository).lower()
                )

                if author_id and repository_id:

                    create_relationship(
                        relationships,
                        author_id,
                        "COMMITTED_TO",
                        repository_id,
                        event,
                    )

        # 6. Person's event explicitly mentions a technology.
        if person_id:

            description_lower = description.lower()

            for entity in technology_entities:

                technology_name = entity["name"].lower()
                technology_id = entity["entity_id"]

                pattern = (
                    r"(?<!\w)"
                    + re.escape(technology_name)
                    + r"(?!\w)"
                )

                if re.search(pattern, description_lower):

                    create_relationship(
                        relationships,
                        person_id,
                        "MENTIONED_TECHNOLOGY",
                        technology_id,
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
                f"Unknown source entity: {relationship_id}"
            )

        if relationship["target_entity_id"] not in entity_ids:
            raise ValueError(
                f"Unknown target entity: {relationship_id}"
            )

        if relationship["event_id"] not in event_ids:
            raise ValueError(
                f"Unknown event: {relationship_id}"
            )

        if not relationship.get("timestamp"):
            raise ValueError(
                f"Missing timestamp: {relationship_id}"
            )

        if not relationship.get("evidence"):
            raise ValueError(
                f"Missing evidence: {relationship_id}"
            )

    return True


def main():

    print("Loading events and entities...")

    events = load_json(INPUT_FILE)
    entities = load_json(ENTITIES_FILE)

    print(f"Loaded events: {len(events)}")
    print(f"Loaded entities: {len(entities)}")

    print("\nExtracting relationships...")

    relationships = extract_relationships(
        events,
        entities,
    )

    print("Validating relationships...")

    validate_relationships(
        relationships,
        entities,
        events,
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            relationships,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\nRELATIONSHIP EXTRACTION SUCCESSFUL!")

    print(f"Total relationships: {len(relationships)}")

    relationship_counts = {}

    for relationship in relationships:

        relationship_type = relationship["relationship_type"]

        relationship_counts[relationship_type] = (
            relationship_counts.get(relationship_type, 0) + 1
        )

    print("\nRelationship type breakdown:")

    for relationship_type, count in sorted(
        relationship_counts.items()
    ):

        print(f"{relationship_type}: {count}")

    print("\nValidation: PASSED")
    print(f"Output saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
