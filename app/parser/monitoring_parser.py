# =============================================================================
# MonitoringParser — Extracts equipment name and path from incident description
# =============================================================================
# The incident description from ServiceNow contains monitoring alert details
# in a specific format. This parser uses regex to extract:
#   - Equipment name  (e.g. "ING_SOL_07") from "Item name: ING_SOL_07"
#   - Monitoring path (e.g. "/System/Core/LC_ING_01/ING_SOL_07") from "Item path: ..."
#
# Returns a MonitoringContext dataclass stored in state["context"].
# =============================================================================

from app.models.context import MonitoringContext
import re


class MonitoringParser:
    """
    Parses the incident description to extract monitoring metadata.
    Uses regex patterns that match the SFMS monitoring message format.
    """

    @staticmethod
    def parse(incident) -> MonitoringContext:
        """
        Extract equipment name and monitoring path from the incident description.

        The description typically looks like:
          "Item name: ING_SOL_07 Last state: good Current state: bad
           Item path: /System/Core/LC_ING_01/ING_SOL_07"

        Args:
            incident — Incident dataclass containing the description field

        Returns:
            MonitoringContext with equipment_name and monitoring_path (or None if not found)
        """
        description = incident.description or ""

        # Extract equipment name — the word right after "Item name:"
        equipment_match = re.search(
            r"Item name:\s*(\S+)",
            description
        )

        # Extract monitoring path — the full path starting with /System/Core/
        path_match = re.search(
            r"Item path:\s*(/System/Core/\S+)",
            description
        )

        return MonitoringContext(
            equipment_name=equipment_match.group(1) if equipment_match else None,
            monitoring_path=path_match.group(1) if path_match else None
        )