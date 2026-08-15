"""Parsing and guardrails for autonomous handoff decisions."""

import json
from typing import Any, Literal

from pydantic import BaseModel, Field

AgentName = Literal["researcher", "architect", "coder", "reviewer", "finish"]

DEFAULT_HANDOFFS: dict[str, AgentName] = {
    "researcher": "architect",
    "architect": "coder",
    "coder": "reviewer",
    "reviewer": "finish",
}


class AgentDecision(BaseModel):
    summary: str = Field(min_length=1)
    artifact: str = Field(min_length=1)
    handoff_to: AgentName
    confidence: float = Field(ge=0, le=1)


def content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    return json.dumps(content, ensure_ascii=False, default=str)


def parse_decision(content: Any, current_agent: str) -> AgentDecision:
    """Parse an agent decision, falling back to the safe default handoff."""
    text = content_to_text(content).strip()
    candidates = [text]
    if text.startswith("```"):
        lines = text.splitlines()
        candidates.append("\n".join(lines[1:-1]).strip())
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        candidates.append(text[start : end + 1])

    for candidate in candidates:
        try:
            return AgentDecision.model_validate_json(candidate)
        except Exception:
            continue

    return AgentDecision(
        summary=text or f"{current_agent} returned no structured summary.",
        artifact=text or "No artifact was returned; human review is required.",
        handoff_to=DEFAULT_HANDOFFS.get(current_agent, "finish"),
        confidence=0,
    )
