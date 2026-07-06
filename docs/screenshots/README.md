# Screenshots

These `.svg` files are **placeholder mockups** used by the root `README.md` so the
project looks complete on GitHub before the stack is running. They approximate the
real dark-theme UI (Module 8).

## Replace with real captures

1. Run the backend (with `ANTHROPIC_API_KEY`, seeded DB, trained model, ingested
   manuals) and the frontend — see [`../DEPLOYMENT.md`](../DEPLOYMENT.md).
2. Capture each page at ~1280×800 in dark mode:
   - **Operations Console** (`/`) — load machine 5 to show status, telemetry,
     high-risk panel and the open work order.
   - **Copilot** (`/copilot`) — run a multi-tool prompt so the tool timeline and
     MCP call-history rail are populated.
   - **History** (`/history`) — with a couple of saved conversations.
3. Save them over these files (PNG is fine — update the links in `README.md` from
   `.svg` to `.png`):

```
docs/screenshots/operations-console.png
docs/screenshots/copilot.png
docs/screenshots/history.png
```

Tip: keep captures consistent (same theme, window size) and crop the browser
chrome for a cleaner look.
