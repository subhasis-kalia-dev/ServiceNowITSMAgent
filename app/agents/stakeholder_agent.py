# =============================================================================
# StakeholderAgent — Generates the stakeholder contact work note
# =============================================================================
# This is the SECOND AI agent called in the workflow, after the stakeholder
# has been identified (via repo lookup in stakeholders.json).
#
# It produces a work note that:
#   - Addresses the stakeholder by name
#   - Requests: 1) Reason for outage, 2) Expected restoration time
#   - States the incident is awaiting stakeholder feedback
#
# The output is posted to ServiceNow work_notes, then the incident is put on hold.
# =============================================================================

from pydantic_ai import Agent

from app.agents import get_model


class StakeholderAgent:

    def __init__(self):
        self._agent = Agent(
            get_model(),
            system_prompt=(
                "You are an experienced L2 Hardware Support Engineer.\n\n"
                "A stakeholder has been identified for the monitored equipment.\n\n"
                "Write a professional ServiceNow work note:\n"
                "- Mention the stakeholder's name.\n"
                "- State that the stakeholder is being contacted.\n"
                "- Request: 1) Reason for the outage, 2) Expected restoration time.\n"
                "- End by stating that the incident is awaiting stakeholder feedback.\n"
                "- Keep it concise and professional.\n"
                "- Start the work note with [AI].\n"
                "- Return ONLY the work note."
            ),
        )

    def generate(self, incident, context, stakeholder) -> str:
        """
        Generate the stakeholder contact work note.

        Args:
            incident    — Incident dataclass
            context     — MonitoringContext with equipment info
            stakeholder — Stakeholder dataclass with the person's name

        Returns:
            A string containing the [AI] work note requesting outage info.
        """
        prompt = (
            f"Incident Number: {incident.number}\n"
            f"Equipment: {context.equipment_name}\n"
            f"Stakeholder: {stakeholder.name}"
        )

        result = self._agent.run_sync(prompt)

        return result.output