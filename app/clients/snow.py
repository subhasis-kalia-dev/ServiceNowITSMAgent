# =============================================================================
# ServiceNow REST API Client
# =============================================================================
# This module provides a thin wrapper around the ServiceNow table API.
#
# Architecture Rule:
#   The client only knows HOW to talk to ServiceNow (HTTP, auth, endpoints).
#   It does NOT know WHAT business action is being performed.
#   Workflow nodes (in app/workflow/node.py) decide WHAT fields to update.
#
# Two public methods:
#   get_incident()   — GET  /api/now/table/incident (read-only)
#   update_incident() — PATCH /api/now/table/incident/{sys_id} (single atomic write)
# =============================================================================

import os
import requests
from dotenv import load_dotenv
from app.models.Incident import Incident

# Load ServiceNow credentials and OpenRouter API key from .env file
load_dotenv()


class ServiceNowClient:

    def __init__(self):
        # Read credentials from environment variables (set in .env)
        self.instance = os.getenv("SNOW_INSTANCE")       # e.g. https://dev123456.service-now.com
        self.username = os.getenv("SNOW_USERNAME")        # e.g. admin
        self.password = os.getenv("SNOW_PASSWORD")        # ServiceNow password

    # -------------------------------------------------------------------------
    # READ: Fetch a single incident by its number (e.g. "INC0010034")
    # -------------------------------------------------------------------------
    def get_incident(self, number: str) -> Incident:
        """
        GET /api/now/table/incident?number=INC0010034
        Returns an Incident dataclass with: sys_id, number, description, work_notes, state
        """
        url = f"{self.instance}/api/now/table/incident"
        params = {
            "sysparm_query": f"number={number}",           # Filter by incident number
            "sysparm_limit": "1",                           # Only return 1 record
            "sysparm_fields": "sys_id,number,short_description,description,work_notes,state",  # Only these columns
            "sysparm_display_value": "true"                  # Return human-readable values (e.g. "On Hold" not "3")
        }
        response = requests.get(
            url=url,
            auth=(self.username, self.password),             # HTTP Basic Auth
            params=params,
            headers={"Accept": "application/json"}
        )
        response.raise_for_status()                          # Raise exception on HTTP 4xx/5xx
        data = response.json()

        if not data["result"]:
            raise Exception(f"Incident {number} not found.")

        incident = data["result"][0]
        # Map the JSON response into our Incident dataclass
        return Incident(
            sys_id=incident.get("sys_id", ""),
            number=incident.get("number", ""),
            short_description=incident.get("short_description", ""),
            description=incident.get("description", ""),
            work_notes=incident.get("work_notes", ""),
            state=incident.get("state", "")
        )

    # -------------------------------------------------------------------------
    # WRITE: Generic single-PATCH update to an incident
    # -------------------------------------------------------------------------
    def update_incident(self, incident: Incident, fields: dict) -> dict:
        """
        PATCH /api/now/table/incident/{sys_id}
        Updates ONLY the fields provided in the `fields` dict.

        This is the ONLY write method in the client.
        Workflow nodes decide WHAT to update by building the `fields` dict.
        Examples of `fields`:
          {"work_notes": "[AI] ..."}
          {"state": "3", "hold_reason": "1", "comments": "[AI] ..."}
          {"work_notes": "[AI] ...", "state": "6", "close_code": "Solution provided", "close_notes": "..."}
        """
        url = f"{self.instance}/api/now/table/incident/{incident.sys_id}"

        response = requests.patch(
            url,
            auth=(self.username, self.password),
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json"
            },
            json=fields                                     # Only the fields the caller wants to update
        )

        response.raise_for_status()
        return response.json()                              # Return the updated record from ServiceNow