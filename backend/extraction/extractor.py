
import json
import re
from pathlib import Path
from collections import defaultdict


# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = BASE_DIR / "data" / "processed" / "unified_events.json"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

ENTITIES_FILE = OUTPUT_DIR / "entities.json"
RELATIONSHIPS_FILE = OUTPUT_DIR / "relationships.json"


# Known entities from our synthetic enterprise dataset
KNOWN_PEOPLE = [
    "Maya Patel",
    "Arjun Mehta",
    "Priya Shah",
    "Rohan Desai"
]

KNOWN_PROJECTS = [
    "AWS-to-GCP Migration"
]

KNOWN_TECHNOLOGIES = [
    "AWS",
    "GCP",
    "Google Cloud Storage",
    "Amazon S3",
    "S3",
    "backend",
    "staging"
]

KNOWN_REPOSITORIES = [
    "nexacloud-backend"
]


def load_events():
    """Load normalized enterprise events."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Unified dataset not found: {INPUT_FILE}"
        )

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        events = json.load(file)

    if not isinstance(events, list):
        raise ValueError("Unified events must be a JSON list.")

    return events


def contains_entity(text, entity):
    """Check whether an entity appears as a complete phrase."""

    pattern = r"(?<!\w)" + re.escape(entity) + r"(?!\w)"

    return re.search(pattern, text, re.IGNORECASE) is not None


def add_entity(entity_store, entity_id, name, entity_type):
    """Add an entity without creating duplicates."""

    entity_store[entity_id] = {
        "entity_id": entity_id,
        "name": name,
        "type": entity_type
    }


def extract_entities(event):
    """Extract known people, projects and technologies."""

    entity_store = {}

    text = " ".join([
        str(event.get("actor") or ""),
        str(event.get("project") or ""),
        str(event.get("description") or ""),
        json.dumps(event.get("original_data", {}))
    ])

    # Extract people
    for person in KNOWN_PEOPLE:
        if contains_entity(text, person):
            entity_id = "PERSON:" + person.lower().replace(" ", "_")

            add_entity(
                entity_store,
                entity_id,
                person,
                "PERSON"
            )

    # Extract project
    for project in KNOWN_PROJECTS:
        if contains_entity(text, project):
            entity_id = "PROJECT:" + project.lower().replace(" ", "_")

            add_entity(
                entity_store,
                entity_id,
                project,
                "PROJECT"
            )

    # Extract technologies and technical concepts
    for technology in KNOWN_TECHNOLOGIES:
        if contains_entity(text, technology):
            entity_id = "TECH:" + technology.lower().replace(" ", "_")

            add_entity(
                entity_store,
                entity_id,
                technology,
                "TECHNOLOGY"
            )

    # Extract repositories
    for repository in KNOWN_REPOSITORIES:
        if contains_entity(text, repository):
            entity_id = "REPO:" + repository.lower()

            add_entity(
                entity_store,
                entity_id,
                repository,
                "REPOSITORY"
            )

    # Extract Jira tickets
    ticket_ids = set(event.get("related_ticket_ids", []))

    if event.get("ticket_id"):
        ticket_ids.add(event["ticket_id"])

    for ticket_id in ticket_ids:
        entity_id = "TICKET:" + ticket_id

        add_entity(
            entity_store,
            entity_id,
            ticket_id,
            "TICKET"
        )

    return list(entity_store.values())


def extract_all_entities(events):
    """Extract unique entities across all events."""

    all_entities = {}

    for event in events:
        for entity in extract_entities(event):
            all_entities[entity["entity_id"]] = entity

    return list(all_entities.values())


def main():
    print("Starting ChronoGraph Entity Extraction...")

    events = load_events()

    entities = extract_all_entities(events)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with open(ENTITIES_FILE, "w", encoding="utf-8") as file:
        json.dump(entities, file, indent=4, ensure_ascii=False)

    print("\n========== ENTITY EXTRACTION SUMMARY ==========")
    print(f"Total events processed: {len(events)}")
    print(f"Unique entities extracted: {len(entities)}")

    entity_counts = defaultdict(int)

    for entity in entities:
        entity_counts[entity["type"]] += 1

    for entity_type, count in sorted(entity_counts.items()):
        print(f"{entity_type}: {count}")

    print(f"\nEntities saved to: {ENTITIES_FILE}")
    print("\nDAY 4 ENTITY EXTRACTION SUCCESSFUL!")


if __name__ == "__main__":
    main()
