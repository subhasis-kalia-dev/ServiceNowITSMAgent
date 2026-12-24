# Nexus — AI-Powered L2 Incident Automation

## Overview

Nexus is an AI agent that automates L2 incident management in ServiceNow. It receives monitoring alerts, identifies equipment stakeholders, and orchestrates the full incident lifecycle — from acknowledgment to resolution — using LangGraph and pydantic-ai.

## How It Works

```
Incident assigned to L2 group
        │
        ▼
  ┌─ Parse monitoring alert ─────────────────────┐
  │  Extract equipment name & path from incident  │
  │  description via regex.                       │
  └───────────────────────────────────────────────┘
        │
        ▼
  ┌─ Generate investigation note ────────────────┐
  │  AI writes [AI] work note: incident received,│
  │  investigation in progress.                  │
  └───────────────────────────────────────────────┘
        │
        ▼
  ┌─ Identify stakeholder ───────────────────────┐
  │  Look up responsible person by equipment name│
  │  in stakeholder registry.                    │
  └───────────────────────────────────────────────┘
        │
        ▼
  ┌─ Contact stakeholder ────────────────────────┐
  │  AI writes work note to stakeholder:         │
  │  "What is the reason and ETA for outage?"    │
  └───────────────────────────────────────────────┘
        │
        ▼
  ┌─ Place incident On Hold ─────────────────────┐
  │  State → On Hold (awaiting caller).          │
  │  Additional comment posted with summary.     │
  └───────────────────────────────────────────────┘
        │
        ▼
  ┌─ Wait for human reply (polling) ─────────────┐
  │  Checks every 30s for new work notes.        │
  └───────────────────────────────────────────────┘
        │
        ▼
  ┌─ Analyze reply via AI ───────────────────────┐
  │  Understands typos, jumbled language.        │
  │  Extracts: equipment status, reason, ETA.    │
  └───────────────────────────────────────────────┘
        │
        ├── Equipment UP ──────► Close incident
        ├── Down + ETA ───────► Apply hold, wait, verify
        └── Down + no ETA ────► Ask for ETA, loop back
```

## Architecture

```
testgraph.py ───► LangGraph (graph.py)
                        │
              ┌─────────┴──────────┐
              │                    │
         node.py (nodes)     state.py (state)
              │
     ┌────────┼────────────┐
     │        │            │
  agents/  clients/     parser/
  (AI)     (ServiceNow)  (regex)
```

## Run

Needs Python 3.10+, a ServiceNow instance (a free developer one works) and an [OpenRouter](https://openrouter.ai) API key.

1. Install the packages: `pip install -r requirements.txt`
2. Create a `.env` file in this folder. Never commit it.

   ```env
   SNOW_INSTANCE=https://your-instance.service-now.com
   SNOW_USERNAME=
   SNOW_PASSWORD=
   OPENROUTER_API_KEY=
   # Optional
   OPENROUTER_MODEL=deepseek/deepseek-v4-flash
   ```

3. Add your equipment and contacts to `app/data/stakeholders.json`.
4. Set `INCIDENT_NUMBER` in `testgraph.py` to the incident you want to process.
5. From this folder, run `python testgraph.py`.

**The agent writes to ServiceNow:** it adds work notes, puts the incident on hold and can close it. Use a test instance. Incident text is also sent to the AI model through OpenRouter.

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Workflow engine | LangGraph |
| AI agents | pydantic-ai (OpenRouter / DeepSeek V4) |
| ServiceNow integration | REST API (single PATCH per action) |
| State management | Python dict (TypedDict) |
| Stakeholder data | JSON file (replaceable with DB) |

## Key Design Decisions

- **Single PATCH per business action**: Work notes, state changes, and resolution codes are sent in one atomic API call.
- **AI analyzes only the delta**: New human replies are extracted and passed to the AI, not the full work note history.
- **Outage reason persisted**: Once learned, stored in state so subsequent nodes (like hold with ETA) don't lose it.
- **Polling, not webhook**: Current prototype polls every 30s. Production would use ServiceNow webhooks or Now Assist.

## Trigger

The design is for an incident being assigned to the L2 support group. The prototype is started by hand for one incident at a time.

## Status

This is a **prototype/demo** project. For production deployment, consider using **ServiceNow Now Assist** ([comparison](vs_now_assist.md)) for native AI capabilities within the ServiceNow platform, or deploy this agent as a microservice with webhook-based triggers, persistent state storage, and structured logging.

---

*Documentation for Nexus prototype — not for production use without architectural review.*