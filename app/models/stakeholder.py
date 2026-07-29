# =============================================================================
# Stakeholder Model
# =============================================================================
# Represents a person responsible for a piece of equipment.
# Loaded from stakeholders.json by the repo layer (app/repo/repo.py).
# =============================================================================

from dataclasses import dataclass


@dataclass
class Stakeholder:
    """
    A stakeholder identified for an equipment.

    Fields:
      name  — Full name of the stakeholder (e.g. "John Smith")
    """
    name: str