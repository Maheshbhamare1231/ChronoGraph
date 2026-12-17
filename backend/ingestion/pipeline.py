
import json
from pathlib import Path
from datetime import datetime, timezone


# Project directory
BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

OUTPUT_FILE = PROCESSED_DIR / "unified_events.json"


def load_json_file(filename):
    """Load a JSON dataset from the raw data folder."""

    file_path = RAW_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError(f"{filename} must contain a JSON list.")

    return data


def normalize_timestamp(timestamp):
    """Convert timestamps into timezone-aware UTC datetimes."""

    parsed = datetime.fromisoformat(
        timestamp.replace("Z", "+00:00")
    )

    if parsed.tzinfo is None:
        raise ValueError(f"Timestamp has no timezone: {timestamp}")

    return parsed.astimezone(timezone.utc)


def normalize_slack(record):
    """Normalize a Slack message."""

    return {
        "event_id": record["event_id"],
        "timestamp": record["timestamp"],
        "source": "slack",
        "actor": record["user"],
        "project": record["project"],
        "description": record["message"],
        "related_ticket_ids": record.get("related_ticket_ids", []),
        "ticket_id": None,
        "original_data": record
    }


def normalize_github(record):
    """Normalize a GitHub commit."""

    return {
        "event_id": record["event_id"],
        "timestamp": record["timestamp"],
        "source": "github",
        "actor": record["author"],
        "project": record["project"],
        "description": record["commit_message"],
        "related_ticket_ids": record.get("related_ticket_ids", []),
        "ticket_id": None,
        "original_data": record
    }


def normalize_jira(record):
    """Normalize a Jira ticket."""

    return {
        "event_id": record["event_id"],
        "timestamp": record["timestamp"],
        "source": "jira",
        "actor": record["assignee"],
        "project": record["project"],
        "description": record["title"] + ": " + record["description"],
        "related_ticket_ids": [record["ticket_id"]],
        "ticket_id": record["ticket_id"],
        "original_data": record
    }


def ingest_data():
    """Load and normalize all enterprise datasets."""

    slack_records = load_json_file("slack_messages.json")
    github_records = load_json_file("github_commits.json")
    jira_records = load_json_file("jira_tickets.json")

    events = []

    for record in slack_records:
        events.append(normalize_slack(record))

    for record in github_records:
        events.append(normalize_github(record))

    for record in jira_records:
        events.append(normalize_jira(record))

    # Validate timestamps and sort events chronologically
    events.sort(
        key=lambda event: normalize_timestamp(event["timestamp"])
    )

    return events


def save_processed_data(events):
    """Save normalized events to the processed folder."""

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(events, file, indent=4, ensure_ascii=False)

    print(f"Output saved: {OUTPUT_FILE}")


def main():
    print("Starting ChronoGraph Data Ingestion...")

    events = ingest_data()

    save_processed_data(events)

    print("\n========== INGESTION SUMMARY ==========")
    print(f"Total events: {len(events)}")

    for source in ["slack", "github", "jira"]:
        count = sum(1 for event in events if event["source"] == source)
        print(f"{source.capitalize()} events: {count}")

    print("\nFirst event:", events[0]["event_id"])
    print("Last event:", events[-1]["event_id"])

    print("\nDAY 3 DATA INGESTION SUCCESSFUL!")


if __name__ == "__main__":
    main()
