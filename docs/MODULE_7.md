# Module 7 — Chat API (FastAPI over the LangGraph Agent)

Wraps the Module 6 agent in an HTTP API: a request/response `POST /chat` and a
streaming `POST /chat/stream`, with conversation history, session ids, structured
JSON, and structured error handling.

## Endpoints

| Method | Path | Body | Returns |
|--------|------|------|---------|
| POST | `/chat` | `ChatRequest` | `ChatResponse` (JSON) |
| POST | `/chat/stream` | `ChatRequest` | `text/event-stream` (SSE) |
| GET | `/health` | – | liveness (Module 0) |
| GET | `/docs` | – | Swagger UI |

`ChatRequest`:
```json
{ "message": "Is machine 5 going to fail?", "session_id": "optional-existing-id" }
```

`ChatResponse`:
```json
{
  "session_id": "9fb76d1e85624f8e93e2ba40955e7fd6",
  "answer": "Machine 5 is at high risk (p=0.96). I recommend opening a work order.",
  "tool_calls": [ { "name": "predict_failure_risk", "args": { "machine_id": 5 } } ],
  "message_count": 4
}
```

## How it works

```
POST /chat ──▶ ChatService.chat(message, session_id)
                 1. resolve/generate session_id
                 2. load history from SessionStore
                 3. agent.ainvoke({messages: history + [Human(message)]})
                 4. persist updated messages back to the session
                 5. extract final answer + tool-call trace  ──▶ ChatResponse
```

### Conversation history
`SessionStore` maps `session_id → list[BaseMessage]`. Each turn loads the prior
history, threads it into the agent, and saves the result — so the model sees the
whole conversation. (Process-local in-memory here; swap for Redis or a LangGraph
checkpointer for multi-instance deployments — same small interface.)

### Session IDs
Omit `session_id` to start a new conversation; the response returns a fresh
`uuid4` hex id. Pass that id back on subsequent turns to continue. A test verifies
that two omitted-id requests get different ids and that reusing an id grows the
history.

### Streaming responses
`POST /chat/stream` returns Server-Sent Events. `ChatService.stream_chat` drives
`agent.astream(..., stream_mode="updates")` and emits one JSON event per step:

```
data: {"type": "session", "session_id": "..."}
data: {"type": "tool_call", "name": "predict_failure_risk", "args": {"machine_id": 5}}
data: {"type": "tool_result", "status": "success", "content": "{\"risk_level\":\"high\",...}"}
data: {"type": "answer", "content": "Machine 5 is at high risk ..."}
data: {"type": "done", "session_id": "...", "answer": "...", "message_count": 4}
data: [DONE]
```

This streams the agent's *reasoning steps* live; token-level streaming is the same
pattern with a streaming-enabled chat model.

### Error handling (structured JSON)
- **Validation** (e.g. empty `message`) → FastAPI returns `422` with the standard
  error body.
- **Domain errors** (`MachineNotFoundError`, `TicketNotFoundError`, etc.) are
  caught by a registered exception handler (`app/api/errors.py`) and returned as:
  ```json
  { "error": "MachineNotFoundError", "detail": "Machine 42 was not found." }
  ```
  with status `404` (not-found domain errors) or `400` (other domain errors).
- **Tool failures inside the agent** are handled within the graph (Module 6) and
  become part of the answer, so a single bad tool call never fails the request.
- In the **stream**, a mid-flight error is emitted as an `{"type":"error",...}`
  event (the 200 status is already sent).

## Project structure (Module 7)

```
app/
├── api/
│   ├── errors.py                 # structured-JSON exception handlers
│   ├── session_store.py          # in-memory conversation history
│   ├── dependencies.py           # get_chat_service (prod singleton, overridable)
│   ├── router.py                 # mounts /chat + /chat/stream
│   └── v1/endpoints/chat.py      # the two endpoints
├── services/chat_service.py      # agent + history + streaming (transport-agnostic)
├── schemas/chat.py               # ChatRequest / ChatResponse / ErrorResponse
└── main.py                       # registers exception handlers
tests/test_chat_api.py            # 7 API tests (overridden scripted agent)
```

## Testing with Swagger

1. Start dependencies and the API:
   ```bash
   docker compose up -d postgres qdrant
   alembic upgrade head && python -m app.database.seed
   python -m app.rag.ingest && python -m app.ml.train
   export ANTHROPIC_API_KEY=...      # pip install langchain-anthropic
   uvicorn app.main:app --reload
   ```
2. Open **http://localhost:8000/docs**.
3. Expand **POST /chat**, click **Try it out**, and send:
   ```json
   { "message": "Which running machines are at risk of failing?" }
   ```
   Execute and read the `ChatResponse` (answer + `tool_calls` + `session_id`).
4. Copy the returned `session_id` and send a follow-up
   (`{ "message": "Open a work order for the worst one", "session_id": "<id>" }`)
   to see conversation history in action.
5. **POST /chat/stream** returns an event stream; Swagger shows the raw SSE body.

## Testing with Postman

1. **Create a request**: `POST http://localhost:8000/chat`,
   Body → **raw** → **JSON**:
   ```json
   { "message": "Is machine 5 going to fail?" }
   ```
   Send → inspect the JSON response; note `session_id`.
2. **Multi-turn**: duplicate the request, set the body's `session_id` to the value
   you received, change the `message`, and send — the agent continues the thread.
3. **Streaming**: `POST http://localhost:8000/chat/stream` with the same JSON body.
   Postman renders the `text/event-stream` chunks; you'll see `session`,
   `tool_call`, `tool_result`, `answer`, `done`, then `[DONE]`.
4. **Error case**: send `{ "message": "" }` → `422`; a message that triggers an
   unknown machine returns the structured `{ "error", "detail" }` body.
5. Optional: save these as a Postman **Collection** and add a test script that
   captures `session_id` into a collection variable
   (`pm.collectionVariables.set("sid", pm.response.json().session_id)`) so the
   follow-up request reuses it automatically.

### Sample cURL

```bash
curl -sX POST localhost:8000/chat -H 'content-type: application/json' \
     -d '{"message":"Is machine 5 going to fail?"}'

curl -N -X POST localhost:8000/chat/stream -H 'content-type: application/json' \
     -d '{"message":"Is machine 5 going to fail?"}'
```

## Testing (automated)

```bash
pytest -v tests/test_chat_api.py
```

Seven tests cover structured JSON, new/continued session ids, history threading,
tool-call reporting, empty-message validation (422), the domain-error handler
(404 structured body), and the SSE event sequence — all with an overridden
scripted agent, so no LLM key or heavy services are needed.

## Git commit message

```
feat: Module 7 — FastAPI chat API over the LangGraph agent

Add POST /chat (structured JSON) and POST /chat/stream (SSE) wrapping the agent.
Introduce ChatService (session history threading via an in-memory SessionStore,
plus streaming of agent steps), Chat request/response schemas, a get_chat_service
dependency (overridable in tests), and structured-JSON domain-error handlers.
Include API tests with a scripted agent covering history, sessions, streaming,
validation and error handling.
```
