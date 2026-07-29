# =============================================================================
# CloseAgent — Generates the incident closing/resolution work note
# =============================================================================
# Called when the stakeholder confirms the equipment is back up and running.
# Produces a professional close note that includes:
#   - Stakeholder confirmation
#   - Equipment name
#   - Resolution statement
#
# The close note is posted to both work_notes and close_notes in a single
# update_incident() call by the close_incident node.
# =============================================================================

from pydantic_ai import Agent
from app.agents import get_model


class CloseAgent:

    def __init__(self):
        self._agent = Agent(
            get_model(),
            system_prompt=(
                "You are SnowAI, an L2 Support Engineer writing a final resolution summary.\n\n"
                "Write a professional ServiceNow work note summarizing the full incident lifecycle.\n"
                "Use bullet points to structure the summary:\n"
                "- What equipment was affected\n"
                "- What was the root cause / reason for downtime\n"
                "- What actions were taken (investigation, stakeholder contact, hold)\n"
                "- Who was the stakeholder and when was the equipment restored\n"
                "- Final status\n\n"
                "Keep it concise but complete. Start with [AI].\n"
                "Return ONLY the work note text."
            ),
        )

    def generate(self, incident, context, stakeholder, outage_reason: str = "") -> str:
        prompt = (
            f"Incident Number: {incident.number}\n"
            f"Equipment: {context.equipment_name}\n"
            f"Stakeholder: {stakeholder.name}\n"
            f"Outage Reason: {outage_reason or 'Unknown initially, later confirmed resolved'}\n"
            f"Status: Stakeholder has confirmed the equipment is back up and running.\n\n"
            f"Generate a bullet-point resolution summary covering the full incident lifecycle."
        )
        result = self._agent.run_sync(prompt)
        return result.output