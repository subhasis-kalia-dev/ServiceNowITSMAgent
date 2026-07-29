# =============================================================================
# LangGraph State Machine — Graph Definition & Routing
# =============================================================================
# This file defines the LangGraph StateGraph and all its edges.
#
# Data flow:
#   START
#     │
#   [parse] → [investigation] → [update] → [find_stakeholder]
#     │                                                  │
#     └──── Initial Pipeline ────────────────────────────┘
#                                                        │
#                                              [stakeholder_note]
#                                                        │
#                                              [update_stakeholder]
#                                                        │
#                                              [on_hold]
#                                                        │
#                                              [wait_reply] ←──┐
#                                                        │     │
#                                            (no reply?) │     │
#                                              ┌─────────┤     │
#                                              │         │     │
#                                            [END]   [analyze]  │
#                                                      │        │
#                                        ┌─────────────┤        │
#                                        │             │        │
#                                   (up?)        (down?)        │
#                                        │             │        │
#                                    [close]    ┌──────┤        │
#                                        │      │      │        │
#                                      [END]  (no ETA)│(has ETA)│
#                                              │      │        │
#                                          [ask_eta] [hold_    │
#                                              │     with_eta] │
#                                          [update_wn]  │      │
#                                              │     [wait_eta]│
#                                              └──[wait_reply]─┘
#
# The [wait_reply] → [wait_reply] loop means the graph ends and testgraph.py
# re-invokes after a sleep. This avoids infinite loops within a single invoke.
# =============================================================================

from langgraph.graph import StateGraph, START, END

from app.workflow.state import IncidentState

from app.workflow.node import (
    parse_monitoring,
    generate_investigation,
    update_investigation,
    find_stakeholder_node,
    generate_stakeholder_note,
    update_stakeholder_note,
    put_incident_on_hold,
    wait_for_reply,
    analyze_reply,
    ask_for_eta,
    update_worknote_node,
    apply_hold_with_eta,
    wait_then_verify,
    close_incident,
)

# Create a new state graph with our IncidentState type
builder = StateGraph(IncidentState)

# =========================================================================
# Register all nodes with the graph
# =========================================================================
builder.add_node("parse", parse_monitoring)
builder.add_node("investigation", generate_investigation)
builder.add_node("update", update_investigation)
builder.add_node("find_stakeholder", find_stakeholder_node)
builder.add_node("stakeholder_note", generate_stakeholder_note)
builder.add_node("update_stakeholder", update_stakeholder_note)
builder.add_node("on_hold", put_incident_on_hold)
builder.add_node("wait_reply", wait_for_reply)
builder.add_node("analyze", analyze_reply)
builder.add_node("ask_eta", ask_for_eta)
builder.add_node("update_wn", update_worknote_node)
builder.add_node("hold_with_eta", apply_hold_with_eta)
builder.add_node("wait_eta", wait_then_verify)
builder.add_node("close", close_incident)

# =========================================================================
# Initial pipeline: START → parse → investigate → update → find_stakeholder
#                    → stakeholder_note → update_stakeholder → on_hold
# =========================================================================
builder.add_edge(START, "parse")
builder.add_edge("parse", "investigation")
builder.add_edge("investigation", "update")
builder.add_edge("update", "find_stakeholder")
builder.add_edge("find_stakeholder", "stakeholder_note")
builder.add_edge("stakeholder_note", "update_stakeholder")
builder.add_edge("update_stakeholder", "on_hold")
builder.add_edge("on_hold", "wait_reply")


# =========================================================================
# Conditional router: After wait_for_reply
#   - "no_reply"  → END (testgraph.py will re-invoke after a sleep)
#   - "has_reply" → analyze (continue to process the new reply)
# =========================================================================
def route_after_wait(state):
    if state.get("phase") == "no_reply":
        return END
    return "analyze"


builder.add_conditional_edges(
    "wait_reply",
    route_after_wait,
    {END: END, "analyze": "analyze"}
)


# =========================================================================
# Conditional router: After analyze_reply
#   - equipment_up → close (stakeholder confirmed restoration)
#   - down + has ETA → hold_with_eta (apply hold with the given ETA)
#   - down + no ETA → ask_eta (request estimated restoration time)
# =========================================================================
def route_after_analysis(state):
    analysis = state.get("reply_analysis")
    if analysis is None:
        return "close"

    if analysis.equipment_up:
        return "close"

    if analysis.equipment_down and analysis.eta_minutes is not None and analysis.eta_minutes > 0:
        return "hold_with_eta"

    if analysis.needs_follow_up:
        return "ask_eta"

    if not analysis.equipment_down and not analysis.equipment_up:
        return "ask_eta"

    return "ask_eta"


builder.add_conditional_edges(
    "analyze",
    route_after_analysis,
    {"close": "close", "hold_with_eta": "hold_with_eta", "ask_eta": "ask_eta"}
)

# =========================================================================
# Response loop edges
#   ask_eta → update_wn → wait_reply (post note, then wait for reply)
#   hold_with_eta → wait_eta → wait_reply (sleep ETA, then verify)
#   close → END (workflow complete)
# =========================================================================
builder.add_edge("ask_eta", "update_wn")
builder.add_edge("update_wn", END)              # Ends here; testgraph re-invokes
builder.add_edge("hold_with_eta", "wait_eta")
builder.add_edge("wait_eta", END)               # Ends here; testgraph re-invokes
builder.add_edge("close", END)

# Compile the graph into a runnable object
graph = builder.compile()