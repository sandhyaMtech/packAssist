# PackAssist — Roadmap & Future Improvements

Prioritized enhancements toward a production deployment. These are **proposals**;
none change existing business logic. Items marked *(backend)* would touch Modules
0–7 and should be scoped as their own modules with approval.

---

## Near-term (highest leverage)

1. **Read-only REST endpoints for the console** *(backend)*
   Expose thin, read-only routes over the *same services* — e.g.
   `GET /machines/{id}`, `GET /machines/{id}/metrics`, `GET /machines/{id}/risk`,
   `GET /tickets?machine_id=`. Today the Operations Console derives this data by
   asking the agent to run read tools, which depends on the LLM and is subject to
   the 500-char `tool_result` truncation. Direct endpoints make the dashboard
   faster, cheaper, and key-independent. The frontend `services/` layer is already
   shaped to drop these in.

2. **Raise / remove the `tool_result` truncation** *(backend)*
   `ChatService._message_events` truncates tool output to 500 chars, which can clip
   large list payloads. Make it configurable so fleet-wide views parse fully.

3. **Authentication & RBAC** *(backend/infra)*
   The reference API is unauthenticated. Add auth in front of `/chat`, and
   role-based limits on the write-capable maintenance tools.

4. **CI/CD**
   GitHub Actions: `ruff` + `black` + `mypy` + `pytest` for the backend and
   `tsc` + `vite build` for the frontend, with a status badge in the README.

---

## Reliability & scale

5. **Shared session store / durable memory** *(backend)*
   Replace the in-memory `SessionStore` with Redis or a **LangGraph checkpointer**
   (Postgres-backed) for horizontal scaling and persistent conversation history.

6. **Human-in-the-loop approval for writes** *(backend)*
   Use a LangGraph checkpointer/interrupt to pause before `create_work_order`,
   `close_ticket`, etc., and require operator confirmation — high value for
   production-system safety.

7. **Rate limiting & quotas**
   Especially on write tools and the LLM-backed endpoints.

8. **Consolidate the dual Qdrant clients** *(backend)*
   The app holds an async Qdrant client (readiness) while RAG uses a separate sync
   one. Unify the lifecycle/config.

---

## AI/ML quality

9. **Model lifecycle & monitoring**
   Version the `failure_model.joblib` artifact, track input/prediction drift, and
   schedule retraining; add an evaluation report to CI.

10. **Retrieval quality**
    Add re-ranking, hybrid (keyword + dense) search, and an evaluation set for the
    RAG pipeline; expand the manual corpus.

11. **Real historian integration**
    Swap `LiveSensorGateway` for an OPC-UA / historian client to use live PLC data
    instead of the deterministic derivation.

12. **Streaming token-level output**
    Extend the SSE stream to token-level model output (same pattern, streaming chat
    model) for a snappier UX.

---

## Product & UX

13. **Fleet overview** on the console (enabled by items 1–2): a grid of all
    machines with status/risk at a glance.
14. **Continue a past conversation** from the History view (hydrate the session
    into the Copilot).
15. **Role-tailored views** — operator vs. supervisor vs. maintenance engineer.
16. **Real screenshots / demo video** replacing the placeholder mockups.

---

## Observability & ops

17. **Metrics & tracing** (OpenTelemetry) alongside the existing structlog JSON;
    per-tool latency and error dashboards.
18. **Resource limits & autoscaling** for the API and (if standalone) the MCP
    servers.
19. **Backups & DR** for `postgres_data` and `qdrant_data`.

---

## Nice-to-have / cleanup

20. Wire the unused `api_v1_prefix` setting or remove it (dead config). *(backend)*
21. Clarify the `TicketStatus.RESOLVED` lifecycle (currently only reachable via
    generic `update_ticket`). *(backend)*
22. Pin the frontend toolchain in CI to Node LTS; add ESLint config to the repo.
