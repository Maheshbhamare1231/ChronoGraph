
import os
from collections import defaultdict


def generate_deterministic_answer(question, sources):
    """Generate a fallback answer using retrieved evidence only."""

    grouped_evidence = defaultdict(list)

    for source in sources:
        grouped_evidence[source["platform"]].append(
            f'{source["actor"]}: {source["evidence"]}'
        )

    answer_parts = [
        f"Based on {len(sources)} historical event(s), "
        "the following evidence was found:"
    ]

    for platform, evidence_items in grouped_evidence.items():
        answer_parts.append(f"\n{platform.upper()} evidence:")

        for evidence in evidence_items:
            answer_parts.append(f"- {evidence}")

    return "\n".join(answer_parts)


def generate_gemini_answer(question, sources):
    """Generate an evidence-grounded answer using Gemini."""

    from google import genai
    from google.genai import types

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("Gemini API key is not configured.")

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    evidence_text = "\n".join(
        [
            (
                f'Event ID: {source["event_id"]}\n'
                f'Actor: {source["actor"]}\n'
                f'Date: {source["date"]}\n'
                f'Platform: {source["platform"]}\n'
                f'Evidence: {source["evidence"]}'
            )
            for source in sources
        ]
    )

    prompt = f"""
You are ChronoGraph, an enterprise historical evidence analysis assistant.

Answer the user's question using ONLY the historical evidence supplied below.

STRICT RULES:
1. Do not invent facts, events, dates, people, or relationships.
2. Do not make claims that are not supported by the evidence.
3. If the evidence does not fully answer the question, clearly say so.
4. Distinguish documented facts from reasonable interpretations.
5. Cite supporting event IDs in square brackets, such as [SLACK-001].
6. Never invent or modify event IDs.
7. Write a clear, concise answer.

USER QUESTION:
{question}

RETRIEVED HISTORICAL EVIDENCE:
{evidence_text}

Write the evidence-grounded answer now.
"""

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=512
        )
    )

    answer = (response.text or "").strip()

    if not answer:
        raise RuntimeError("Gemini returned an empty answer.")

    return answer


def generate_answer(question, retrieval_result):
    """Generate an AI answer with deterministic fallback."""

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
            "confidence": "LOW",
            "generation_method": "none"
        }

    sources = []

    for event in events:
        description = event.get("description", "")

        if not isinstance(description, str) or not description.strip():
            continue

        sources.append({
            "event_id": event.get("event_id", "Unknown"),
            "actor": event.get("actor", "Unknown"),
            "date": event.get("timestamp", "Unknown"),
            "platform": event.get("source", "Unknown"),
            "evidence": description.strip()
        })

    if not sources:
        return {
            "question": question,
            "answer": "Retrieved events did not contain usable evidence.",
            "sources": [],
            "total_evidence": 0,
            "confidence": "LOW",
            "generation_method": "none"
        }

    try:
        answer = generate_gemini_answer(question, sources)
        generation_method = "gemini"

    except Exception:
        answer = generate_deterministic_answer(question, sources)
        generation_method = "deterministic_fallback"

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "total_evidence": len(sources),
        "confidence": "EVIDENCE_AVAILABLE",
        "generation_method": generation_method
    }
