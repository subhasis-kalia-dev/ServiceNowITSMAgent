# =============================================================================
# Stakeholder Repository — Looks up stakeholder by equipment name
# =============================================================================
# Reads from a local JSON file (app/data/stakeholders.json) that maps
# equipment names to their responsible stakeholders.
#
# This is a simple data lookup — not an API call. In production, this
# could be replaced with a CMDB query or HR database lookup.
#
# Called by the find_stakeholder_node in the workflow.
# =============================================================================

import json
from app.models.stakeholder import Stakeholder


def find_stakeholder(equipment_name: str) -> Stakeholder | None:
    """
    Find the stakeholder responsible for a given piece of equipment.

    Args:
        equipment_name — The equipment identifier (e.g. "ING_SOL_07")

    Returns:
        Stakeholder dataclass if found, or None if no match.

    Data source:
        app/data/stakeholders.json  — Format: [{"equipment": "...", "stakeholder": "...", ...}]
    """
    with open("app/data/stakeholders.json", "r") as file:
        data = json.load(file)

    for item in data:
        if item["equipment"] == equipment_name:
            return Stakeholder(
                name=item["stakeholder"]
            )

    return None