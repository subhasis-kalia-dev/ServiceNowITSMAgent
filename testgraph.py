# =============================================================================
# SnowAI Workflow — Entry Point
# =============================================================================
# This script is the main entry point for the SnowAI L2 automation workflow.
# It performs the following steps in a continuous loop:
#
# 1. Fetches an incident from ServiceNow by its number
# 2. Initializes the workflow state
# 3. Invokes the LangGraph state machine (graph.invoke)
# 4. If the workflow is waiting for a human reply, polls every 30 seconds
# 5. When the workflow completes (incident resolved), exits
#
# Usage:
#   cd C:\Users\Subhasis\Desktop\PythonSnow\snowai_pydantic
#   python testgraph.py
#
# The script runs indefinitely until the workflow reaches "completed" phase.
# =============================================================================

import time
import sys
from app.clients.snow import ServiceNowClient
from app.workflow.graph import graph
from app.parser.worknote_parser import WorkNoteParser

# Create the ServiceNow client (reads credentials from .env)
client = ServiceNowClient()

# Incident to process — change this to test with different incidents
INCIDENT_NUMBER = "INC0010049"

print(f"Starting SnowAI workflow for {INCIDENT_NUMBER}...\n")

# Step 1: Fetch the incident from ServiceNow
incident = client.get_incident(INCIDENT_NUMBER)

# Step 2: Initialize the workflow state
# This state dict is passed through every LangGraph node.
# Each node reads from and writes to this dict.
state = {
    "incident": incident,                          # The ServiceNow incident
    "context": None,                                # Parsed monitoring info
    "stakeholder": None,                            # Responsible person
    "investigation_worknote": "",                   # AI-generated initial note
    "stakeholder_worknote": "",                     # AI-generated stakeholder note
    "reply_analysis": None,                         # AI analysis of human reply
    "last_known_human_notes": WorkNoteParser.parse(incident.work_notes),  # Snapshot for detecting new replies
    "new_human_notes": "",                          # Delta: new human reply text
    "hold_eta_minutes": None,                       # ETA from stakeholder
    "outage_reason": "",                            # Known outage reason (persisted)
    "phase": ""                                     # Current workflow phase
}

# Step 3: Continuous polling loop
# The LangGraph is invoked repeatedly. Each invocation runs one "segment"
# of the workflow and returns. If waiting for a human reply, we sleep
# and check again.
while True:
    try:
        # Invoke the state machine — runs from START until it hits END
        result = graph.invoke(state)
        phase = result.get("phase", "")
        print(f"\n>>> Phase: {phase}")

        # Workflow complete — incident is resolved/closed
        if phase == "completed":
            print("\n=== WORKFLOW COMPLETE ===")
            print("Incident has been resolved. Exiting.")
            sys.exit(0)

        # Waiting for stakeholder reply — continue polling
        if phase == "no_reply":
            print("--- No new reply yet. Checking again in 30 seconds... ---")

        # Save the updated state for the next invocation
        state = result

    except Exception as e:
        # Log any errors but keep running
        print(f"\nError: {e}")
        print("--- Retrying in 30 seconds... ---")

    # Wait before polling again
    time.sleep(30)

    # Refresh the incident from ServiceNow to get the latest work_notes
    try:
        state["incident"] = client.get_incident(INCIDENT_NUMBER)
    except Exception as e:
        print(f"Could not refresh incident: {e}")