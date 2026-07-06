# Module 6 — LangGraph Agent

The capstone: a LangGraph agent that receives an operator's question, decides
which tools to call, uses RAG for documentation and the ML model for prediction,
chains writes when needed, and produces a final grounded answer. It ties together
Modules 2–5.

## The reasoning graph

```
        ┌─────────┐   has tool calls    ┌─────────┐
START ─▶│  agent  │────────────────────▶│  tools  │
        │ (LLM)   │◀────────────────────│ (exec)  │
        └────┬────┘   results appended  └─────────┘
             │ no tool calls
             ▼
            END
```

(Rendered live via `agent.get_graph().draw_mermaid()`; see `docs/agent_graph.mermaid`.)

### Nodes

- **`agent`** — prepends the system prompt and calls the tool-bound LLM on the
  conversation so far. Its reply either contains `tool_calls` (it wants data/
  actions) or is the final natural-language answer.
- **`tools`** — executes every tool call in the latest agent message and appends
  one `ToolMessage` per call. Every tool error is caught here and returned as an
  error `ToolMessage`, so a failure is data the model can react to, never a crash.

### Edges

- `START → agent` — every turn begins with the LLM.
- `agent → route → {tools | END}` — the **conditional edge** that implements tool
  selection: if the LLM emitted tool calls, go to `tools`; otherwise finish.
- `tools → agent` — the loop: after tools run, the model reconsiders with the new
  results and either calls more tools or answers.

### State

A single reducer-managed conversation list:

```python
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
```

`add_messages` means each node returns only the messages it produced and
LangGraph appends/merges them by id. The whole decision context — question, tool
calls, tool results — lives in this list, which keeps the graph simple and makes
it trivial to add a checkpointer (persistent memory / human-in-the-loop) later.

### Tool selection

Selection is **LLM-driven**, guided by three levers:

1. **Tool descriptions** — every tool's docstring is written for the model
   (e.g. "call predict_failure_risk for failure/risk questions"), and typed args
   (enums like `ProductionLine`, `Severity`) constrain what it can pass.
2. **System prompt** — explicit routing rules: machine-data tools for live state,
   `predict_failure_risk` for risk, `search_manuals` for procedures/fault codes,
   maintenance tools to act.
3. **The conditional edge** — mechanically turns the model's `tool_calls` into
   execution and loops, so multi-step plans (predict → look up manual → open work
   order) emerge without hard-coded flow.

### Error handling

- **Tool failures** are caught in the `tools` node and returned as
  `ToolMessage(status="error", ...)`; the model reads the error and recovers
  (retries differently, or explains it to the user). Verified by a test that
  requests a non-existent machine and still ends with a helpful answer.
- **Unknown tool name** → a clear error ToolMessage rather than an exception.
- **Runaway loops** → a `max_iterations` guard in `route` force-stops after N
  agent turns; LangGraph's `recursion_limit` is a second backstop.
- **Domain validation** stays in the services (Modules 2/4/5), so the agent
  inherits "machine not found", "model not trained", transaction rollback, etc.

### Future scalability

- **More tools/servers**: add a tool to `build_tools` (or another MCP server to
  `mcp_client`) — no graph change; the LLM discovers it from its description.
- **Real MCP transport**: swap in-process tools for `app.agent.mcp_client.load_mcp_tools()`
  (via `langchain-mcp-adapters`) to run the servers as independent, separately
  scaled processes. Graph and prompts are unchanged — the MCP boundary is the
  seam.
- **Memory & HITL**: attach a LangGraph checkpointer to persist `messages` across
  turns and to pause before write tools for human approval.
- **Specialized sub-agents**: the single agent node can become a supervisor
  routing to per-domain sub-graphs as the toolset grows.
- **Streaming & observability**: `astream_events` streams tokens/tool steps to a
  UI; structlog already emits per-tool traces.

## Project structure (Module 6)

```
app/agent/
├── config.py       # AgentSettings (model, temperature, max_iterations)
├── state.py        # AgentState (messages + add_messages reducer)
├── llm.py          # ChatModel protocol + build_chat_model (ChatAnthropic) + SYSTEM_PROMPT
├── tools.py        # ToolDependencies + build_tools (12 tools mirroring the MCP tools)
├── graph.py        # build_agent: nodes, edges, routing, error handling
├── mcp_client.py   # production transport: load tools from the live MCP servers
└── run.py          # CLI: wire real services + LLM, run a query
tests/test_agent.py # scripted-LLM end-to-end tests (no API key needed)
```

The agent's twelve tools mirror the MCP tool contracts exactly — all five
machine-data tools, all five maintenance tools, ML `predict_failure_risk`, and RAG
`search_manuals` — so the same graph runs whether tools come in-process or over MCP.

## Example conversations

### 1) Prediction + RAG + action (multi-tool chain)

Real trace produced by the graph (scripted model over seeded services):

```
[USER]  Machine 5 seems to be overheating — is it going to fail, what does the
        manual say, and open a ticket if needed.
[AGENT→tool]  predict_failure_risk({"machine_id": 5})
[TOOL]        {"machine_name":"Capper-05","failure_probability":0.85,"risk_level":"high",...}
[AGENT→tool]  search_manuals({"query": "overheating high temperature fault"})
[TOOL]        [{"text":"### Fault E-205: Glue temperature out of range ...","source":"cartoner_cx200.md"}]
[AGENT→tool]  create_work_order({"machine_id":5,"issue":"High predicted failure risk; overheating","severity":"high"})
[TOOL]        {"ticket":{"ticket_id":31,"machine_id":5,"status":"open",...}}
[AGENT→final] Machine 5 (Capper-05) is HIGH risk (p≈0.9). The manual points to the
              thermocouple / hot-melt tank for temperature faults. I opened a
              high-severity work order for machine 5.
```

The agent looped `agent→tools` three times, each time choosing the next tool from
the previous result, then answered.

### 2) Documentation lookup (RAG only)

```
[USER]  How do I fix glue temperature faults on the cartoner?
[AGENT→tool]  search_manuals({"query":"glue temperature out of range fault"})
[TOOL]        [{"source":"cartoner_cx200.md","section":"Troubleshooting > Fault E-205 ...", ...}]
[AGENT→final] Per the Cartoner CX-200 manual (Fault E-205), the hot-melt tank is
              outside 155–165 °C. Let it reach temperature; if it never heats,
              check the heater cartridge and thermocouple.
```

### 3) Error recovery

```
[USER]  Show metrics for machine 9999.
[AGENT→tool]  get_machine_metrics({"machine_id": 9999})
[TOOL error]  ERROR calling get_machine_metrics: Machine 9999 was not found.
[AGENT→final] I couldn't find machine 9999 — please check the id (machines are 1–20).
```

## How to run

Tests (no API key, no servers — scripted model + seeded services):

```bash
pip install -r requirements.txt
pytest -v tests/test_agent.py
```

Live (against a real model):

```bash
docker compose up -d postgres qdrant
alembic upgrade head && python -m app.database.seed
python -m app.rag.ingest        # manuals
python -m app.ml.train          # model
export ANTHROPIC_API_KEY=...     # and: pip install langchain-anthropic
python -m app.agent.run "Which running machines are at risk, and open work orders for the worst one?"
```

## Git commit message

```
feat: Module 6 — LangGraph agent orchestrating all tools

Add a LangGraph StateGraph agent (agent<->tools loop with a conditional edge)
that plans tool calls over the machine-data, RAG search, ML prediction and
maintenance tools. Provider-agnostic ChatModel protocol (ChatAnthropic in prod,
scripted model in tests), in-process tool wrappers mirroring the MCP contracts,
an optional MCP transport loader, centralized tool-error handling, and a
max-iteration guard. Include end-to-end tests with a scripted LLM (no API key)
covering prediction, RAG, multi-tool writes, error recovery and the loop guard.
```
