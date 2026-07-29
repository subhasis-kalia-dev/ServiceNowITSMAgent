# =============================================================================
# ReplyAnalysisAgent — AI that understands human stakeholder replies
# =============================================================================
# The stakeholder writes free-text work notes in ServiceNow. These can be
# jumbled, have typos, or use informal language. This agent reads the reply
# and extracts structured data (ReplyAnalysis) so the workflow can decide
# what to do next.
#
# Key capability: It understands misspellings like "runnning", "minuts",
# "powr outge" etc. and maps them to structured fields.
#
# Returns a ReplyAnalysis dataclass directly (via pydantic_ai output_type).
# =============================================================================

from pydantic_ai import Agent
from app.agents import get_model
from app.models.reply_analysis import ReplyAnalysis


class ReplyAnalysisAgent:

    def __init__(self):
        # output_type=ReplyAnalysis means the AI returns a structured dataclass, not raw text
        self._agent = Agent(
            get_model(),
            output_type=ReplyAnalysis,
            system_prompt=(
                "You are an AI that analyzes stakeholder replies in ServiceNow work notes.\n\n"
                "The stakeholder writes in informal language with typos and misspellings. "
                "You MUST understand the intent.\n\n"
                "RULES for each field:\n\n"
                "equipment_up = True if the stakeholder says ANY of these (even with typos):\n"
                "  - \"up and running\", \"back online\", \"is up\", \"is working\", \"can close\"\n"
                "  - This takes priority over historical context.\n\n"
                "equipment_down = True if they say equipment is currently down/outage.\n"
                "  - If they say \"will be up in X min\" → down=True (currently down), up=False.\n\n"
                "eta_minutes = extract the NUMBER if they mention minutes/hours:\n"
                "  - \"in 3 minute\", \"5 mins\", \"10 min\", \"1 hour\" (convert hours to minutes)\n"
                "  - Even with typos: \"minuts\", \"minite\", \"mintues\" — understand it's minutes.\n"
                "  - If no time estimate mentioned, use JSON null.\n\n"
                "outage_reason = the reason if mentioned (e.g. \"power outage\", \"power cut\").\n\n"
                "needs_follow_up = True ONLY if critical info is missing.\n"
                "  - If they gave ETA → no follow-up needed.\n"
                "  - If equipment is up → no follow-up needed.\n"
                "  - If down with no ETA → needs_follow_up=True (ask for ETA).\n\n"
                "IMPORTANT: Use JSON null (without quotes) for missing values. "
                "Treat spelling errors leniently."
            ),
        )

    def analyze(self, work_notes: str, stakeholder_name: str, equipment_name: str) -> ReplyAnalysis:
        """
        Analyze a stakeholder's human-written reply and extract structured info.

        Args:
            work_notes        — The new human reply text (delta, not full history)
            stakeholder_name  — Name of the stakeholder (for context)
            equipment_name    — Name of the affected equipment (for context)

        Returns:
            ReplyAnalysis dataclass with equipment status, ETA, follow-up needs.
        """
        prompt = (
            f"Stakeholder: {stakeholder_name}\n"
            f"Equipment: {equipment_name}\n"
            f"Stakeholder Reply Work Notes:\n{work_notes}"
        )
        result = self._agent.run_sync(prompt)
        return result.output