
import json
import re
from pathlib import Path
from datetime import datetime, timezone


PROJECT_ROOT = Path(__file__).resolve().parents[2]
EVENTS_FILE = PROJECT_ROOT / "data" / "processed" / "unified_events.json"


STOP_WORDS = {
    "the", "is", "was", "were", "are", "a", "an", "and",
    "or", "of", "to", "in", "on", "for", "with", "by",
    "who", "what", "when", "where", "how", "did", "does",
    "do", "me", "show", "tell", "about", "during", "from"
}


def load_events():
    """Load normalized historical events from JSON."""

    if not EVENTS_FILE.exists():
        raise FileNotFoundError(
            f"Events file not found: {EVENTS_FILE}"
        )

    with open(EVENTS_FILE, "r", encoding="utf-8") as file:
        events = json.load(file)

    if not isinstance(events, list):
        raise ValueError("Unified events must be a JSON list.")

    return events


def tokenize(text):
    """Convert text into searchable lowercase keywords."""

    words = re.findall(r"[a-zA-Z0-9]+", str(text).lower())

    return [
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    ]


def parse_date(date_string, end_of_day=False):
    """Parse an optional date or ISO timestamp."""

    if not date_string:
        return None

    try:
        parsed = datetime.fromisoformat(
            date_string.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        if len(date_string) == 10 and end_of_day:
            parsed = parsed.replace(
                hour=23,
                minute=59,
                second=59,
                microsecond=999999
            )

        return parsed.astimezone(timezone.utc)

    except ValueError as error:
        raise ValueError(
            f"Invalid date or timestamp: {date_string}"
        ) from error


def retrieve_events(
    question,
    start_date=None,
    end_date=None,
    source=None,
    top_k=5
):
    """
    Retrieve historical events using weighted keyword scoring.

    Optional filters:
    - start_date
    - end_date
    - source: slack, github, jira
    - top_k: maximum results
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
        raise ValueError("top_k must be a positive integer.")

    if source and source.lower() not in {"slack", "github", "jira"}:
        raise ValueError("Source must be slack, github, or jira.")

    start = parse_date(start_date)
    end = parse_date(end_date, end_of_day=True)

    if start and end and start > end:
        raise ValueError("start_date cannot be after end_date.")

    query_words = set(tokenize(question))

    if not query_words:
        raise ValueError("Question contains no searchable keywords.")

    events = load_events()
    results = []

    for event in events:

        timestamp = datetime.fromisoformat(
            event["timestamp"].replace("Z", "+00:00")
        ).astimezone(timezone.utc)

        # Date filtering
        if start and timestamp < start:
            continue

        if end and timestamp > end:
            continue

        # Source filtering
        if source and event["source"].lower() != source.lower():
            continue

        original_data = event.get("original_data", {})

        # Separate searchable fields
        description_words = set(
            tokenize(event.get("description", ""))
        )

        title_words = set(
            tokenize(original_data.get("title", ""))
        )

        actor_words = set(
            tokenize(event.get("actor", ""))
        )

        ticket_words = set(
            tokenize(
                " ".join(event.get("related_ticket_ids", []))
                + " "
                + (event.get("ticket_id") or "")
            )
        )

        event_id_words = set(
            tokenize(event.get("event_id", ""))
        )

        # Weighted relevance calculation
        relevance_points = 0
        matched_words = set()

        for word in query_words:

            if word in description_words:
                relevance_points += 3
                matched_words.add(word)

            elif word in title_words:
                relevance_points += 2
                matched_words.add(word)

            elif word in actor_words:
                relevance_points += 2
                matched_words.add(word)

            elif word in ticket_words or word in event_id_words:
                relevance_points += 1
                matched_words.add(word)

        # Ignore events with weak keyword overlap.
        if not matched_words:
            continue

        score = relevance_points / (len(query_words) * 3)

        # Minimum relevance threshold
        if score < 0.25:
            continue

        results.append({
            "event_id": event["event_id"],
            "timestamp": event["timestamp"],
            "source": event["source"],
            "actor": event["actor"],
            "project": event["project"],
            "description": event["description"],
            "related_ticket_ids": event.get(
                "related_ticket_ids", []
            ),
            "ticket_id": event.get("ticket_id"),
            "matched_keywords": sorted(matched_words),
            "relevance_score": round(score, 3),
            "evidence": event["description"]
        })

    # Highest relevance first, newest event first for ties.
    results.sort(
        key=lambda item: (
            item["relevance_score"],
            item["timestamp"]
        ),
        reverse=True
    )

    return {
        "question": question,
        "filters": {
            "start_date": start_date,
            "end_date": end_date,
            "source": source
        },
        "total_matches": len(results),
        "returned_results": min(top_k, len(results)),
        "results": results[:top_k]
    }


if __name__ == "__main__":

    print("ChronoGraph Retrieval Engine")
    print("Loading historical events...")

    events = load_events()

    print(f"Loaded {len(events)} events successfully.")
