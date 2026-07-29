# =============================================================================
# MonitoringContext Model
# =============================================================================
# Stores the parsed information extracted from the incident description.
# Created by MonitoringParser.parse() and stored in state["context"].
#
# This is passed to AI agents (WorkNoteAgent, StakeholderAgent) so they
# can reference the equipment name, monitoring path, and stakeholder details
# when generating work notes.
# =============================================================================

from dataclasses import dataclass


@dataclass
class MonitoringContext:
    """
    Context extracted from the monitoring alert description.

    Fields:
      equipment_name    — The affected equipment (e.g. "ING_SOL_07")
      monitoring_path   — The full monitoring path in the system (e.g. "/System/Core/LC_ING_01/ING_SOL_07")
      stakeholder       — Person responsible for this equipment (populated later by repo lookup)
      team              — Support team name
      email             — Stakeholder's email address
    """
    equipment_name: str | None
    monitoring_path: str | None
    stakeholder: str | None = None
    team: str | None = None
    email: str | None = None