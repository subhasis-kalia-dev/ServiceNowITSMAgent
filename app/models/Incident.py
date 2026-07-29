
# =============================================================================
# Incident Model
# =============================================================================
# A plain Python dataclass representing a ServiceNow incident record.
# This is a data transfer object (DTO) — no logic, just fields.
#
# Populated by ServiceNowClient.get_incident() from the REST API JSON response.
# Passed through the LangGraph workflow state as state["incident"].
# =============================================================================

from dataclasses import dataclass


@dataclass
class Incident:
    """
    Maps directly to the ServiceNow incident table columns we care about.

    Fields:
      sys_id             — Unique record identifier in ServiceNow
      number             — Human-readable incident number (e.g. "INC0010034")
      short_description  — Brief summary of the incident (from monitoring alert)
      description        — Full description including monitoring details
      work_notes         — Journal field containing all work note entries (AI + human)
      state              — Current state as display value (e.g. "New", "In Progress", "On Hold")
    """
    sys_id: str
    number: str
    short_description: str
    description: str
    work_notes: str
    state: str = ""