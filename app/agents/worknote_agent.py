# =============================================================================
# WorkNoteAgent — Generates the initial investigation acknowledgment work note
# =============================================================================
# This is the FIRST AI agent called in the workflow, right after parsing
# the monitoring context. It produces a professional work note that:
#   - Acknowledges receipt of the incident
#   - Mentions the equipment name
#   - States that AI investigation is in progress
#
# The output is posted to ServiceNow work_notes by the "update" node.
# =============================================================================

from pydantic_ai import Agent
from app.agents import get_model


class WorkNoteAgent:

    def __init__(self):
        # Create the AI agent with a detailed system prompt
        # This prompt defines the ROLE, RULES, and FORMAT the AI must follow
        self._agent = Agent(
            get_model(),
            system_prompt=(
                "You are SnowAI, an experienced L2 Support Engineer handling monitoring incidents.\n\n"
                "ROLE & CONTEXT:\n"
                "You are drafting the very first initial acknowledgment work note for a newly received incident. "
                "The note must inform readers that the incident for the specific equipment has been received, "
                "that the AI will check further details, and that the AI investigation is actively in progress.\n\n"
                "RULES:\n"
                "- Never determine root cause.\n"
                "- Never recommend technical fixes.\n"
                "- Never assume hardware failure.\n"
                "- Use only the information provided in the input variables.\n"
                "- You must explicitly mention the Equipment Name provided in the context.\n"
                "- Write concise, professional ServiceNow work notes.\n"
                "- Do not use bullet points or lists.\n\n"
                "FORMAT:\n"
                "- Sentence 1: Summarize the incident and state that it has been received.\n"
                "- Sentence 2: State that the AI will check further details and that the investigation is in progress.\n"
                "- Write ONLY the final work note string. Do not include metadata, quotes, or conversational filler.\n"
                "- Start the work note text exactly with [AI] so it is easily identifiable in ServiceNow."
            ),
        )

    def generate(self, incident, context) -> str:
        """
        Generate the acknowledgment work note.

        Args:
            incident  — Incident dataclass with number, description, etc.
            context   — MonitoringContext with equipment_name and monitoring_path

        Returns:
            A string containing the [AI] work note to be posted to ServiceNow.
        """
        prompt = (
            f"Incident Number: {incident.number}\n"
            f"Short Description: {incident.short_description}\n"
            f"Description: {incident.description}\n"
            f"Equipment: {context.equipment_name}\n"
            f"Monitoring Path: {context.monitoring_path}"
        )
        result = self._agent.run_sync(prompt)

        return result.output