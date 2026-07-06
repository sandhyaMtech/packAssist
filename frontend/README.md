# Module 8 — Enterprise React Frontend

A production-quality operator console for PackAssist, built **around the existing
FastAPI backend (Modules 0–7)**. No backend API was modified. The UI is designed
to feel like software a factory operator or production supervisor uses — a
control-room console, not a consumer chatbot.

Verified: `tsc --noEmit` passes clean and `vite build` succeeds (2,059 modules).

---

## Tech stack

React 19 · TypeScript · Vite 6 · TailwindCSS 3 · shadcn/ui (Radix + CVA) ·
TanStack React Query · React Router 6 · Framer Motion · lucide-react.

---

## Folder structure

```
frontend/
├── index.html                     # Vite entry; boots dark by default
├── vite.config.ts                 # dev proxy → FastAPI :8000, "@/" alias
├── tailwind.config.js             # shadcn token theme + factory status palette
├── .env.example                   # VITE_API_BASE_URL / PROXY / MACHINE_COUNT
└── src/
    ├── main.tsx                   # providers: QueryClient, Theme, Tooltip, Router
    ├── App.tsx                    # route table
    ├── index.css                  # design tokens (light/dark CSS variables)
    ├── lib/
    │   └── utils.ts               # cn(), humanize(), toPercent(), formatTime()
    ├── types/                     # 1:1 mirrors of the backend Pydantic DTOs
    │   ├── chat.ts                #   ChatRequest/Response, SSE StreamEvent union,
    │   │                          #   ToolExecution, ChatMessage view models
    │   ├── machine.ts maintenance.ts prediction.ts health.ts  index.ts
    ├── services/                  # the ONLY layer that talks HTTP
    │   ├── apiClient.ts           # fetch wrapper, ApiError, base-URL resolution
    │   ├── chatService.ts         # POST /chat + streamChat() SSE async-generator
    │   ├── healthService.ts       # /health, /health/ready (accepts 503)
    │   ├── toolResultParser.ts    # pair tool_call↔tool_result; type by tool name
    │   └── sessionStore.ts        # localStorage transcript persistence
    ├── context/
    │   └── ThemeContext.tsx       # dark/light, persisted, OS-aware default
    ├── hooks/
    │   ├── useHealth.ts           # React Query poll of readiness
    │   ├── useChatStream.ts       # streaming chat state machine
    │   ├── useAssetSnapshot.ts    # machine snapshot via scoped agent tool calls
    │   ├── useSessions.ts         # history list/load/delete
    │   └── useTheme.ts
    ├── components/
    │   ├── ui/                    # shadcn primitives (button, card, badge, input,
    │   │                          #   switch, tooltip, scroll-area, separator, skeleton)
    │   ├── layout/                # Sidebar, Topbar, HealthIndicator, ThemeToggle
    │   ├── chat/                  # ChatMessage(List), ChatInput, ToolTimeline,
    │   │                          #   ToolCallItem, McpCallHistory, StreamingIndicator
    │   ├── machines/              # MachineStatusCard, SensorMetricsCard, StatusBadge
    │   ├── maintenance/           # TicketCard, TicketList
    │   ├── prediction/            # RiskPanel, RiskBadge
    │   └── common/                # SectionHeader, EmptyState, AssetSelector
    ├── layouts/
    │   └── AppLayout.tsx          # sidebar rail + routed content
    └── pages/
        ├── OperationsConsolePage.tsx   # asset status/telemetry/risk/tickets
        ├── CopilotPage.tsx             # streaming chat + MCP call history
        └── HistoryPage.tsx             # replay past conversations
```

---

## How it connects to the backend (no backend changes)

The backend exposes exactly four HTTP routes: `GET /health`, `GET /health/ready`,
`POST /chat`, `POST /chat/stream`. Everything the UI shows is derived from those.

- **Chat / streaming.** `chatService.streamChat()` POSTs to `/chat/stream` and
  parses the Server-Sent-Events frames itself (the browser `EventSource` is
  GET-only). It yields the backend's typed events: `session · tool_call ·
  tool_result · answer · done · error`.
- **Tool timeline & reasoning.** `tool_call` and `tool_result` events are paired
  FIFO into `ToolExecution`s (the tools node runs calls in request order) and
  rendered as the agent's visible reasoning, tagged by MCP server
  (machine-data vs maintenance) and read/write.
- **Operations Console data.** There is **no REST endpoint** for machine, ticket
  or prediction data — that data lives behind the agent's MCP tools. So the
  console asks the agent to run the specific read tools for one machine and
  parses the typed tool results (`MachineStatusDTO`, `MachineMetricsDTO`,
  `FailureRiskDTO`, `TicketDTO`). **This is real backend data, never hardcoded.**
- **Health.** `useHealth` polls `/health/ready` every 15 s; the top-bar pill
  shows live Postgres/Qdrant state.
- **CORS.** The backend ships no CORS middleware, so **dev uses a Vite proxy**
  (`/chat`, `/health` → `http://localhost:8000`). For production, serve the built
  `dist/` behind the same origin / a reverse proxy, or set `VITE_API_BASE_URL`.

### Design note for Module 9 (proposed, not implemented — per handover rule 9)

Two backend constraints shape the console and would be worth revisiting **in the
backend**, but were intentionally left unchanged here:

1. **No read REST endpoints.** Exposing thin read-only routes (e.g.
   `GET /machines/{id}`, `GET /machines/{id}/risk`, `GET /tickets?machine_id=`)
   backed by the *same services* would let the console fetch structured data
   directly instead of round-tripping through the LLM — faster, cheaper, and not
   dependent on an API key. The frontend `services/` layer is structured so this
   would be a drop-in addition.
2. **`tool_result` is truncated to 500 chars** in `ChatService._message_events`.
   Large list payloads (e.g. `get_all_running_machines`) can exceed that and fail
   to parse, which is why the console uses per-machine scoped queries. Raising or
   removing that cap (or adding the endpoints above) would enable fleet-wide
   views. The parser already skips unparsable payloads gracefully.

These are recommendations only — I did not modify the backend.

---

## Features delivered

Enterprise chat interface · conversation history (persisted client-side) ·
streaming responses · tool-execution timeline · agent-reasoning visualization ·
MCP tool-call history (per-server) · machine status cards · sensor telemetry with
alert thresholds · maintenance ticket cards · predictive-maintenance panel
(probability, risk band, top factors, recommendation) · dark mode · responsive
layout (sidebar collapses to a mobile tab bar; panels reflow) · professional
control-room styling.

---

## Responsive design

- **≥ md:** left sidebar rail + content; console cards in a 2-up grid.
- **< md:** sidebar hides, navigation moves to a top tab bar; grids stack to one
  column; the MCP history rail (Copilot) hides below `xl`.
- Fluid containers, `min-w-0` truncation guards, and scroll regions keep long
  machine names, transcripts and tool payloads contained on any width.

---

## Run it

Prerequisites: Node ≥ 18 and the PackAssist backend running with a live agent
(seeded DB, trained model, ingested manuals, `ANTHROPIC_API_KEY`) — see the
repo root README and Modules 5–7.

```bash
# 1) Backend (from PackAssist/), e.g.:
docker compose up -d postgres qdrant
alembic upgrade head && python -m app.database.seed
python -m app.rag.ingest && python -m app.ml.train
export ANTHROPIC_API_KEY=...     # required for /chat
uvicorn app.main:app --reload    # http://localhost:8000

# 2) Frontend
cd frontend
cp .env.example .env             # defaults are fine for local dev
npm install
npm run dev                      # http://localhost:5173  (proxies to :8000)
```

> If a partial `node_modules/` already exists in this folder, delete it first
> (`rm -rf node_modules`) — it may be a leftover from a prior environment.

Health-only smoke test (no LLM key needed): start the backend, open the app —
the top-bar health pill should read **Systems nominal** and `/health/ready`
returns 200.

## Build & verify

```bash
npm run typecheck   # tsc --noEmit — passes clean
npm run build       # tsc + vite build → dist/
npm run preview     # serve the production build locally
```

---

## Testing instructions

**Operations Console (`/`)**
1. Enter a machine id (1–20) and click **Load asset**.
2. The agent runs `get_machine_status`, `get_machine_metrics`,
   `predict_failure_risk`, and `get_open_tickets`; the cards populate from the
   parsed tool results. Try machine **5** (hot/high-vibration → high risk) vs
   machine **1** (cool → low risk).
3. The **Data lineage** timeline shows exactly which backend tools produced the
   snapshot.

**Copilot (`/copilot`)**
1. Ask *"Which machines are currently running?"* — watch tool calls stream.
2. Ask *"Is machine 5 going to fail, and open a high-severity work order if so"* —
   observe the multi-tool chain (predict → search_manuals → create_work_order)
   in the timeline and the **MCP tool calls** rail (machine-data vs maintenance).
3. Send an empty message → the box stays disabled (client) / backend returns 422.
4. Ask about a non-existent machine (e.g. 9999) → the agent surfaces the domain
   error in the answer, and the tool step shows an error state.

**History (`/history`)**
- Past conversations appear here (stored on this device). Select one to replay
  its transcript and tool timeline; delete removes it.

**Dark mode / responsive**
- Toggle the sun/moon in the top bar. Narrow the window below `md` to see the
  sidebar collapse into the mobile tab bar and grids stack.

---

## Notes

- `useChatStream` keeps its own transcript for display; the backend threads
  server-side history by `session_id` (we send only the new message + that id).
- All colors come from CSS variables in `index.css`, so theming is a token swap.
- Bundle is a single chunk (~512 kB / 162 kB gzip); acceptable for an internal
  console. Code-splitting by route is a straightforward future optimization.
