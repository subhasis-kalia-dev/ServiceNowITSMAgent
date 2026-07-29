# InmationSnowAIAgent vs ServiceNow Now Assist

## Feature Comparison

| Feature | Python + LangGraph (Current) | ServiceNow Now Assist |
|---------|------------------------------|----------------------|
| **Workflow engine** | LangGraph — full control over state, branching, and loops | Flow Designer — limited branching, no native loops |
| **AI model** | Any OpenRouter model (DeepSeek V4, GPT-4, Claude, etc.) | ServiceNow's proprietary NLU model only |
| **System prompt** | Fully customizable — specific rules for typos, ETA extraction, false alert handling | Pre-defined prompt templates — limited customization |
| **Multi-turn conversation** | Maintains full conversation state across multiple interactions | No built-in conversation memory — requires custom tables |
| **Delta analysis** | Sends only the NEW human reply to AI (avoids context confusion) | Sends full work note history — old context can confuse analysis |
| **Retry & verification** | Retries up to 3 times with state verification after each action | Single attempt — no retry on failure |
| **Wait/sleep mid-flow** | `time.sleep(60)` — waits for ETA duration, then verifies | Not possible natively — requires scheduled jobs or escalation rules |
| **Outage reason persistence** | Stores reason in state so it is not lost when stakeholder replies without restating it | No equivalent — each AI call is stateless |
| **Error handling** | try/except per node, graceful degradation, console logging | System logs only — hard to trace AI decisions |
| **Stakeholder lookup** | JSON file or any database via custom code | CMDB or custom table via Flow Designer |
| **Deployment** | Python script on local machine | Native within ServiceNow — no external dependencies |
| **API calls** | Single PATCH per business action | Single PATCH per action |
| **Cost** | OpenRouter API cost only | Requires Now Assist subscription license |

## Disadvantages of Now Assist for This Use Case

### 1. Cannot handle multi-turn conversations reliably
The core of this workflow is a back-and-forth with the stakeholder: ask ETA → wait → reply → verify → confirm → close. Now Assist processes each event in isolation. It does not remember what question it asked or what phase the conversation is in. You would need to build a custom tracking table and write scripts to manage state — essentially rebuilding what LangGraph gives you for free.

### 2. No equivalent of `wait_then_verify`
The ETA wait cycle (sleep for N minutes, then post a verification work note) cannot be implemented in Flow Designer alone. You would need a scheduled job, a business rule, or a separate Flow triggered by a timer event. This splits the logic across multiple unrelated modules, making it harder to maintain and debug.

### 3. AI prompt rigidity
The ReplyAnalysisAgent prompt is finely tuned to handle typos ("runnning", "minuts", "powr outge"), understand ambiguous phrases ("false alert please close"), and extract structured data (ETA in minutes). Now Assist's pre-built prompts do not offer this level of control. You would get lower accuracy on informal or misspelled replies.

### 4. No retry on business rule conflicts
You experienced a ServiceNow business rule reverting the state from Resolved to On Hold. Your Python code retries and verifies. Now Assist would make one attempt, log it as success, and the incident would remain in the wrong state without any alert.

### 5. Harder to debug
Your project prints every step with phase, analysis results, and state. Now Assist logs are scattered across the system log and do not provide a clean end-to-end trace of what the AI decided and why.

---

**Bottom line**: Now Assist is suitable for single-step AI tasks (generate a work note, summarize a ticket). This project requires multi-turn stateful orchestration with custom AI prompts, retry logic, and sleep cycles — areas where Python + LangGraph is significantly more capable than Now Assist today.