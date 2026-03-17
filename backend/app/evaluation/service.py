"""AI Evaluation service — scores yachts against use-case profile criteria."""

import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

import anthropic

from app.ingestion.vector_store import VectorStore

MODEL = "claude-sonnet-4-6"
CONTEXT_CHUNKS = 5

CRITERION_PROMPT = """\
You are an expert yacht evaluation advisor. Score the following yacht on the criterion below.

Yacht: {yacht_name}
Criterion: {criterion_name}
Description: {criterion_description}

Checklist summary:
{checklist_summary}

Relevant document excerpts:
{context}

Respond with ONLY a JSON object in this exact format:
{{
  "score": <number 0-10>,
  "reasoning": "<1-3 sentences explaining the score>",
  "citations": [
    {{"doc_id": <int or null>, "chunk_index": <int>, "text": "<excerpt>"}}
  ]
}}
Score 10 = excellent fit, 0 = very poor fit. Use null citations if no relevant documents found."""

SUMMARY_PROMPT = """\
You evaluated the yacht "{yacht_name}" against the profile "{profile_name}".

Criteria scores:
{criteria_summary}

Overall weighted score: {overall_score:.1f}/10

Write a 2-3 sentence executive summary of this yacht's suitability. Be specific and concise."""


def _format_checklist(responses: list[dict[str, Any]]) -> str:
    if not responses:
        return "(No checklist responses recorded.)"
    lines = []
    for r in responses:
        status = r.get("response", "?").upper()
        text = r.get("item_text", "")
        notes = r.get("notes") or ""
        lines.append(f"  [{status}] {text}" + (f" — {notes}" if notes else ""))
    return "\n".join(lines)


def _extract_score(text: str) -> dict[str, Any]:
    """Parse Claude's JSON response, falling back gracefully."""
    raw = text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    try:
        result: dict[str, Any] = json.loads(raw)
        return result
    except json.JSONDecodeError:
        # Try to extract a number from the text
        match = re.search(r"\b(\d+(?:\.\d+)?)\b", raw)
        score = float(match.group(1)) if match else 5.0
        score = max(0.0, min(10.0, score))
        return {"score": score, "reasoning": raw[:300], "citations": []}


class EvaluationService:
    def __init__(self, vector_store: VectorStore, anthropic_client: anthropic.Anthropic) -> None:
        self.vector_store = vector_store
        self.client = anthropic_client

    def evaluate(
        self,
        yacht_name: str,
        collection_ids: list[int] | None,
        criteria: list[dict[str, Any]],
        checklist_responses: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if not criteria:
            return {
                "overall_score": 0.0,
                "summary": "No criteria defined for this profile.",
                "criteria_scores": [],
                "sources": [],
            }

        checklist_summary = _format_checklist(checklist_responses)
        all_sources: list[dict[str, Any]] = []

        def _score_criterion(
            criterion: dict[str, Any],
        ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
            name = criterion.get("name", "")
            description = criterion.get("description") or name
            weight = float(criterion.get("weight", 1.0))

            chunks = self.vector_store.query(
                text=f"{name}: {description}",
                collection_ids=collection_ids,
                n_results=CONTEXT_CHUNKS,
            )

            context_parts = []
            for chunk in chunks:
                doc_id = chunk["metadata"].get("doc_id", "?")
                chunk_idx = chunk["metadata"].get("chunk_index", 0)
                context_parts.append(f"[Doc {doc_id}, chunk {chunk_idx}]\n{chunk['text']}")
            context = (
                "\n\n---\n\n".join(context_parts)
                if context_parts
                else "(No relevant documents found.)"
            )

            prompt = CRITERION_PROMPT.format(
                yacht_name=yacht_name,
                criterion_name=name,
                criterion_description=description,
                checklist_summary=checklist_summary,
                context=context,
            )

            response = self.client.messages.create(
                model=MODEL,
                max_tokens=512,
                messages=[{"role": "user", "content": prompt}],
            )
            parsed = _extract_score(response.content[0].text)  # type: ignore[union-attr]

            raw_score = float(parsed.get("score", 5.0))
            score = max(0.0, min(10.0, raw_score))

            criterion_result = {
                "name": name,
                "score": score,
                "reasoning": parsed.get("reasoning", ""),
                "weight": weight,
                "citations": parsed.get("citations", []),
            }
            sources = [
                {
                    "doc_id": chunk["metadata"].get("doc_id"),
                    "chunk_index": chunk["metadata"].get("chunk_index", 0),
                    "text": chunk["text"][:200],
                    "score": round(max(0.0, 1.0 - chunk.get("distance", 0.5)), 4),
                }
                for chunk in chunks
            ]
            return criterion_result, sources

        # Score all criteria in parallel
        criteria_scores: list[dict[str, Any]] = [{}] * len(criteria)
        with ThreadPoolExecutor(max_workers=len(criteria)) as executor:
            future_to_index = {
                executor.submit(_score_criterion, c): i for i, c in enumerate(criteria)
            }
            for future in as_completed(future_to_index):
                idx = future_to_index[future]
                result, sources = future.result()
                criteria_scores[idx] = result
                all_sources.extend(sources)

        # Weighted average
        total_weight = sum(c["weight"] for c in criteria_scores)
        if total_weight > 0:
            overall = sum(c["score"] * c["weight"] for c in criteria_scores) / total_weight
        else:
            overall = sum(c["score"] for c in criteria_scores) / len(criteria_scores)
        overall = round(max(0.0, min(10.0, overall)), 2)

        # Generate summary
        criteria_summary = "\n".join(
            f"  {c['name']} ({c['weight']:.2f}): {c['score']:.1f}/10 — {c['reasoning'][:100]}"
            for c in criteria_scores
        )
        profile_name = "this profile"
        summary_prompt = SUMMARY_PROMPT.format(
            yacht_name=yacht_name,
            profile_name=profile_name,
            criteria_summary=criteria_summary,
            overall_score=overall,
        )
        summary_response = self.client.messages.create(
            model=MODEL,
            max_tokens=256,
            messages=[{"role": "user", "content": summary_prompt}],
        )
        summary = summary_response.content[0].text.strip()  # type: ignore[union-attr]

        return {
            "overall_score": overall,
            "summary": summary,
            "criteria_scores": criteria_scores,
            "sources": all_sources,
        }
