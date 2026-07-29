# =============================================================================
# LangGraph Workflow Nodes
# =============================================================================
# Each function in this file is a single "node" in the LangGraph state machine.
# Every node:
#   1. Receives the current IncidentState dict
#   2. Performs ONE business action (parse, generate AI text, update ServiceNow)
#   3. Returns the updated state for the next node
#
# Architecture rule: Nodes decide WHAT to do, not HOW.
#   - They build a fields dict for the ServiceNow update
#   - They call client.update_incident() ONCE per business action
# =============================================================================

import time
from app.parser.monitoring_parser import MonitoringParser
from app.agents.worknote_agent import WorkNoteAgent
from app.clients.snow import ServiceNowClient
from app.repo.repo import find_stakeholder
from app.agents.stakeholder_agent import StakeholderAgent
from app.agents.reply_agent import ReplyAnalysisAgent
from app.agents.close_agent import CloseAgent
from app.parser.worknote_parser import WorkNoteParser

# ---------------------------------------------------------------------------
# Global singletons (shared across all nodes)
# ---------------------------------------------------------------------------
client = ServiceNowClient()           # ServiceNow REST API wrapper
worknote_agent = WorkNoteAgent()      # AI for initial acknowledgment
stakeholder_agent = StakeholderAgent()  # AI for stakeholder contact
reply_agent = ReplyAnalysisAgent()    # AI for understanding human replies
close_agent = CloseAgent()            # AI for close/resolution notes

# ---------------------------------------------------------------------------
# Phases that indicate the initial pipeline is already complete.
# If phase is any of these, initial nodes skip immediately (idempotent).
# ---------------------------------------------------------------------------
RESPONSE_PHASES = frozenset({
    "waiting_reply", "no_reply", "has_reply",
    "waiting_eta", "waiting_restoration", "verifying", "completed"
})

# Terminal states in ServiceNow (display values from sysparm_display_value=true)
TERMINAL_STATES = frozenset({"Resolved", "Closed", "Canceled"})


# =========================================================================
# NODE: parse_monitoring
# =========================================================================
# Reads the incident description and extracts:
#   - Equipment name (e.g. "ING_SOL_07")
#   - Monitoring path (e.g. "/System/Core/LC_ING_01/ING_SOL_07")
# Stores result in state["context"] as a MonitoringContext dataclass.
#
# Also checks if incident is already resolved/closed — if so, skips
# the entire initial pipeline to prevent re-opening.
# =========================================================================

def parse_monitoring(state):

    # Re-fetch incident to get the actual current state from ServiceNow
    fresh = client.get_incident(state["incident"].number)
    state["incident"] = fresh

    # If incident is already in a terminal state, skip everything
    if state["incident"].state in TERMINAL_STATES:
        print(f"\n===== Incident already {state['incident'].state} — skipping =====")
        state["phase"] = "completed"
        return state

    # Skip if already past the initial pipeline (re-invoke guard)
    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== PARSE NODE =====")

    # Use regex to extract equipment name and path from the incident description
    state["context"] = MonitoringParser.parse(
        state["incident"]
    )

    return state


# =========================================================================
# NODE: generate_investigation
# =========================================================================
# Calls the WorkNoteAgent AI to generate the first acknowledgment work note.
# The AI receives: incident number, description, equipment name, monitoring path.
# Result is stored in state["investigation_worknote"] (not yet posted).
# =========================================================================

def generate_investigation(state):

    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== INVESTIGATION NODE =====")

    # AI generates the [AI] work note text
    state["investigation_worknote"] = (
        worknote_agent.generate(
            state["incident"],
            state["context"]
        )
    )

    return state


# =========================================================================
# NODE: update_investigation
# =========================================================================
# Posts the investigation work note to ServiceNow.
# Single API call via client.update_incident() with only work_notes field.
# =========================================================================

def update_investigation(state):

    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== UPDATE NODE =====")

    # Single PATCH: only update the work_notes journal field
    client.update_incident(
        state["incident"],
        {"work_notes": state["investigation_worknote"]}
    )

    return state


# =========================================================================
# NODE: find_stakeholder_node
# =========================================================================
# Looks up the stakeholder responsible for this equipment.
# Reads from app/data/stakeholders.json (local repo).
# Stores result in state["stakeholder"] — used later for generating
# the stakeholder contact work note.
# =========================================================================

def find_stakeholder_node(state):

    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== FIND STAKEHOLDER NODE =====")

    equipment = state["context"].equipment_name

    # Look up stakeholder by equipment name in the JSON repo
    stakeholder = find_stakeholder(equipment)

    state["stakeholder"] = stakeholder

    print(state["stakeholder"])

    return state


# =========================================================================
# NODE: generate_stakeholder_note
# =========================================================================
# Calls the StakeholderAgent AI to generate a work note that contacts
# the identified stakeholder, asking for outage reason and ETA.
# Result is stored in state["stakeholder_worknote"] (not yet posted).
# =========================================================================

def generate_stakeholder_note(state):

    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== GENERATE STAKEHOLDER NOTE =====")

    # AI generates the [AI] stakeholder contact note
    state["stakeholder_worknote"] = (
        stakeholder_agent.generate(
            state["incident"],
            state["context"],
            state["stakeholder"]
        )
    )

    return state


# =========================================================================
# NODE: update_stakeholder_note
# =========================================================================
# Posts the stakeholder contact work note to ServiceNow.
# Single API call via client.update_incident() with only work_notes field.
# =========================================================================

def update_stakeholder_note(state):

    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== UPDATE STAKEHOLDER NOTE =====")

    # Single PATCH: only update the work_notes journal field
    client.update_incident(
        state["incident"],
        {"work_notes": state["stakeholder_worknote"]}
    )

    return state


# =========================================================================
# NODE: put_incident_on_hold
# =========================================================================
# Transitions the incident to "On Hold" state with an additional comment
# explaining the reason. This is a SINGLE atomic PATCH that updates:
#   - state: "3" (On Hold)
#   - hold_reason: "1" (Awaiting caller)
#   - comments: The [AI] investigation completed note
#
# After updating, re-fetches the incident to verify the state persisted.
# =========================================================================

def put_incident_on_hold(state):

    if state.get("phase") in RESPONSE_PHASES:
        return state

    print("\n===== PUT INCIDENT ON HOLD =====")

    note = (
        f"[AI] Investigation completed for {state['incident'].number}. "
        f"Stakeholder {state['stakeholder'].name} has been contacted for "
        f"equipment {state['context'].equipment_name}. "
        f"Incident placed On Hold awaiting stakeholder response."
    )

    # Single atomic PATCH: state + hold_reason + comments all at once
    client.update_incident(state["incident"], {
        "state": "3",
        "hold_reason": "1",
        "comments": note
    })

    # Verify the state was persisted by re-fetching from ServiceNow
    verified = client.get_incident(state["incident"].number)
    print(f"Verified: incident state = {verified.state}")
    state["incident"] = verified

    # Take a snapshot of current human notes so we can detect new ones later
    state["last_known_human_notes"] = WorkNoteParser.parse(verified.work_notes)
    state["new_human_notes"] = ""
    state["phase"] = "waiting_reply"

    return state


# =========================================================================
# NODE: wait_for_reply
# =========================================================================
# Polls ServiceNow for new human-written work notes.
# Compares current human notes against the last known snapshot.
# If no change → sets phase to "no_reply" (graph ends, testgraph retries).
# If new notes → extracts the delta and sets phase to "has_reply" (graph continues).
# =========================================================================

def wait_for_reply(state):

    print("\n===== WAIT FOR HUMAN REPLY =====")

    # Re-fetch the incident to get the latest work_notes
    incident = client.get_incident(state["incident"].number)
    state["incident"] = incident

    # Extract only human-written notes (filter out [AI] and timestamps)
    current_human = WorkNoteParser.parse(incident.work_notes)
    previous_human = state["last_known_human_notes"]

    if current_human == previous_human:
        print("No new human reply yet.")
        state["phase"] = "no_reply"
        return state

    # Compute the delta — only the NEW human reply text
    delta = current_human.replace(previous_human, "").strip()
    state["new_human_notes"] = delta if delta else current_human
    state["last_known_human_notes"] = current_human
    state["phase"] = "has_reply"
    print(f"New human reply detected:\n{delta[:200]}")

    return state


# =========================================================================
# NODE: analyze_reply
# =========================================================================
# Passes the NEW human reply to the ReplyAnalysisAgent AI.
# The AI returns a structured ReplyAnalysis with:
#   - equipment_up / equipment_down
#   - outage_reason
#   - eta_minutes
#   - needs_follow_up
#
# The router (in graph.py) uses this analysis to decide the next node.
# =========================================================================

def analyze_reply(state):

    print("\n===== ANALYZE REPLY =====")

    # Use only the delta (new notes), not the full history
    new_notes = state.get("new_human_notes", "")
    if not new_notes:
        new_notes = WorkNoteParser.parse(state["incident"].work_notes)

    # AI extracts structured data from the free-text reply
    analysis = reply_agent.analyze(
        new_notes,
        state["stakeholder"].name,
        state["context"].equipment_name
    )

    state["reply_analysis"] = analysis
    
    if analysis.outage_reason:
        state["outage_reason"] = analysis.outage_reason

    print(f"Analysis: up={analysis.equipment_up}, down={analysis.equipment_down}, "
          f"reason={analysis.outage_reason}, eta={analysis.eta_minutes}min, "
          f"follow_up={analysis.needs_follow_up}")

    return state


# =========================================================================
# NODE: ask_for_eta
# =========================================================================
# The stakeholder said equipment is down but did NOT provide an ETA.
# Generates a work note asking for the expected restoration time.
# This note is posted by the update_worknote_node that follows.
# =========================================================================

def ask_for_eta(state):

    print("\n===== ASK FOR ETA =====")

    note = (
        f"[AI] We have noted the {state['reply_analysis'].outage_reason or 'outage'} "
        f"as the reason for the downtime on equipment {state['context'].equipment_name}. "
        f"Could you please provide the expected recovery time so we can update the incident record accordingly?"
    )

    state["investigation_worknote"] = note
    if state["reply_analysis"].outage_reason:
        state["outage_reason"] = state["reply_analysis"].outage_reason
    state["phase"] = "waiting_eta"
    state["new_human_notes"] = ""  # Clear so next wait_for_reply detects fresh notes

    return state


# =========================================================================
# NODE: update_worknote_node
# =========================================================================
# Generic node to post a work note that was generated by a previous node.
# Single API call via client.update_incident() with only work_notes.
# Used after ask_for_eta.
# =========================================================================

def update_worknote_node(state):

    print("\n===== UPDATE WORK NOTE =====")

    # Single PATCH: only update the work_notes journal field
    client.update_incident(
        state["incident"],
        {"work_notes": state["investigation_worknote"]}
    )

    return state


# =========================================================================
# NODE: apply_hold_with_eta
# =========================================================================
# The stakeholder gave an ETA for restoration. Posts a work note noting
# the ETA and transitions the incident to On Hold — all in ONE PATCH.
# After this, the wait_then_verify node will sleep for ETA minutes.
# =========================================================================

def apply_hold_with_eta(state):

    print("\n===== APPLY HOLD WITH ETA =====")

    eta = state["reply_analysis"].eta_minutes
    state["hold_eta_minutes"] = eta

    note = (
        f"[AI] Stakeholder {state['stakeholder'].name} reported that equipment "
        f"{state['context'].equipment_name} is down due to "
        f"{state.get('outage_reason') or state['reply_analysis'].outage_reason or 'unknown reasons'}. "
        f"Expected recovery time: {eta} minutes. "
        f"Incident placed On Hold pending restoration."
    )

    # Single atomic PATCH: work_note + state + hold_reason all at once
    client.update_incident(state["incident"], {
        "work_notes": note,
        "state": "3",
        "hold_reason": "1"
    })

    state["new_human_notes"] = ""
    state["phase"] = "waiting_restoration"

    return state


# =========================================================================
# NODE: wait_then_verify
# =========================================================================
# Waits for the ETA duration (sleeps), then posts a work note asking the
# stakeholder to confirm if the equipment is back online. The graph then
# loops back to wait_for_reply for the stakeholder's confirmation reply.
# =========================================================================

def wait_then_verify(state):

    print("\n===== WAIT FOR ETA =====")

    eta = state["hold_eta_minutes"] or 1
    print(f"Waiting {eta} minute(s) before verifying restoration...")

    # Sleep for the promised duration (demo: 1 minute per iteration)
    for i in range(eta):
        print(f"  ...{eta - i} minute(s) remaining")
        time.sleep(60)

    print("Hold period expired. Asking stakeholder for confirmation.")

    note = (
        f"[AI] The hold period for incident {state['incident'].number} has now expired. "
        f"Could you please confirm whether equipment {state['context'].equipment_name} "
        f"is back online and fully operational? "
        f"If still down, please provide a revised ETA."
    )

    # Single PATCH: post the verification work note
    client.update_incident(
        state["incident"],
        {"work_notes": note}
    )

    state["new_human_notes"] = ""
    state["phase"] = "verifying"

    return state


# =========================================================================
# NODE: close_incident
# =========================================================================
# The stakeholder confirmed the equipment is up and running.
# Generates a close note via CloseAgent AI, then posts it AND resolves
# the incident in a SINGLE atomic PATCH:
#   - work_notes: The [AI] close note
#   - state: "6" (Resolved)
#   - close_code: "Solution provided"
#   - close_notes: The same [AI] close note
# =========================================================================

def close_incident(state):

    print("\n===== CLOSE INCIDENT =====")

    # AI generates the closing/resolution work note
    close_note = close_agent.generate(
        state["incident"],
        state["context"],
        state["stakeholder"],
        outage_reason=state.get("outage_reason", "")
    )

    client.update_incident(state["incident"], {
        "work_notes": close_note,
        "state": "7",
        "close_code": "Solution provided",
        "close_notes": close_note
    })

    # Verify the close persisted (retry up to 3 times if a business rule reverts it)
    for attempt in range(3):
        verified = client.get_incident(state["incident"].number)
        state["incident"] = verified
        if verified.state in ("Closed", "Resolved", "Canceled"):
            break
        print(f"State reverted to {verified.state}, re-applying close (attempt {attempt + 2})...")
        client.update_incident(state["incident"], {
            "state": "7",
            "close_code": "Solution provided",
            "close_notes": close_note
        })

    state["new_human_notes"] = ""
    state["phase"] = "completed"
    print("Incident resolution complete.")

    return state