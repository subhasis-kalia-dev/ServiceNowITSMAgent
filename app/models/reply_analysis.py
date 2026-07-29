# =============================================================================
# ReplyAnalysis Model
# =============================================================================
# Structured output from the ReplyAnalysisAgent (AI agent).
# The AI reads the stakeholder's free-text reply and extracts structured fields.
#
# This dataclass is used as pydantic_ai's `output_type`, meaning the AI
# returns a ReplyAnalysis instance directly (not raw text).
# =============================================================================

from dataclasses import dataclass


@dataclass
class ReplyAnalysis:
    """
    AI's interpretation of a stakeholder's human-written reply.

    Fields:
      equipment_down      — True if stakeholder says equipment is currently down
      equipment_up        — True if stakeholder says equipment is back up/running
      outage_reason       — The reason for the outage if mentioned (e.g. "power outage")
      eta_minutes         — Estimated time until restoration in minutes (null if not given)
      needs_follow_up     — True if critical info is missing (e.g. down but no ETA)
      follow_up_question  — What to ask next if needs_follow_up is True
    """
    equipment_down: bool
    equipment_up: bool
    outage_reason: str | None
    eta_minutes: int | None
    needs_follow_up: bool
    follow_up_question: str | None