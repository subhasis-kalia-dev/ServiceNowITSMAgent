# =============================================================================
# IncidentState — LangGraph workflow state definition
# =============================================================================
# This TypedDict defines the complete state object that flows through every
# node in the LangGraph workflow. Think of it as a "shared whiteboard" that
# every node can read from and write to.
#
# Each key is a field that one node writes and another node (or multiple)
# reads. The graph routes conditionally based on the "phase" field.
# =============================================================================

from typing import TypedDict

from app.models.Incident import Incident
from app.models.context import MonitoringContext
from app.models.stakeholder import Stakeholder
from app.models.reply_analysis import ReplyAnalysis


class IncidentState(TypedDict):
    """
    Workflow state — passed between all LangGraph nodes.

    Fields:
      incident                  — The ServiceNow incident (re-fetched periodically)
      context                   — Parsed monitoring info (equipment name, path)
      stakeholder               — Responsible person found via repo lookup
      investigation_worknote    — AI-generated initial acknowledgment note
      stakeholder_worknote      — AI-generated stakeholder contact note
      reply_analysis            — AI's structured analysis of human reply
      last_known_human_notes    — Snapshot of human notes (used to detect new replies)
      new_human_notes           — Delta: only the NEW human reply not yet analyzed
      hold_eta_minutes          — Estimated restoration time from stakeholder
      outage_reason             — Known outage reason (persisted once learned)
      phase                     — Current workflow phase (drives conditional routing)
    """

    incident: Incident
    context: MonitoringContext
    stakeholder: Stakeholder | None
    investigation_worknote: str
    stakeholder_worknote: str
    reply_analysis: ReplyAnalysis | None
    last_known_human_notes: str
    new_human_notes: str
    hold_eta_minutes: int | None
    outage_reason: str
    phase: str