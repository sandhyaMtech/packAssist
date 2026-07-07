---
title: PackAssist
emoji: 🏭
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# PackAssist — Shop-Floor Operator Copilot

Enterprise agentic-AI assistant for packaging manufacturers: live machine data,
RAG over machine manuals, ML failure prediction, a maintenance approval workflow,
role-based logins, and a team chatroom.

This Space runs the whole app in one container (FastAPI + React + SQLite +
embedded Qdrant + the trained model). The only secret required is
`GROQ_API_KEY` (free from https://console.groq.com/keys).

> **Note:** this is the content for the Hugging Face **Space** `README.md`. The
> YAML block at the top configures the Space (Docker SDK, port 7860). See
> `docs/DEPLOY.md` in the repo for step-by-step deployment instructions.
