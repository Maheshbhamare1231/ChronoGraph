
from collections import defaultdict


def generate_answer(question, retrieval_result):
    """Generate a deterministic answer from retrieved historical events."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(retrieval_result, dict):
        raise ValueError("Retrieval result must be a dictionary.")

    events = retrieval_result.get("results", [])

    if not events:
        return {
            "question": question,
            "answer": (
                "I could not find sufficient historical evidence "
                "to answer this question."
            ),
            "sources": [],
            "total_evidence": 0,
            "confidence": "LOW"
        }

    grouped_evidence = defaultdict(list)
    sources = []

    for event in events:
        description = event.get("description", "").strip()

        if not description:
            continue

        actor = event.get("actor", "Unknown")
        timestamp = event.get("timestamp", "Unknown")
        source = event.get("source", "Unknown")
        event_id = event.get("event_id", "Unknown")

        grouped_evidence[source].append(
            f"{actor}: {description}"
        )

        sources.append({
            "event_id": event_id,
            "actor": actor,
            "date": timestamp,
            "platform": source,
            "evidence": description
        })

    if not sources:
        return {
            "question": question,
            "answer": "Retrieved events did not contain usable evidence.",
            "sources": [],
            "total_evidence": 0,
            "confidence": "LOW"
        }

    answer_parts = [
        f"Based on {len(sources)} historical event(s), "
        "the following evidence was found:"
    ]

    for platform, evidence_items in grouped_evidence.items():
        answer_parts.append(f"\n{platform.upper()} evidence:")

        for evidence in evidence_items:
            answer_parts.append(f"- {evidence}")

    return {
        "question": question,
        "answer": "\n".join(answer_parts),
        "sources": sources,
        "total_evidence": len(sources),
        "confidence": "EVIDENCE_AVAILABLE"
    }
