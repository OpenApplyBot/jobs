# Connect an AI assistant

[Browse listings](https://openapplybot.pages.dev/jobs/) · [Try a search](https://openapplybot-mcp.om-khalane-dev.workers.dev/v1/search_jobs?query=engineer) · [OpenAPI](https://openapplybot-mcp.om-khalane-dev.workers.dev/openapi.json)

For clients that accept remote Streamable HTTP MCP servers, add this URL with no authentication.

```text
https://openapplybot-mcp.om-khalane-dev.workers.dev/mcp
```

Use the custom connector or MCP settings in compatible ChatGPT, Claude, OpenClaw or Hermes installations. Availability depends on client version and workspace permissions. For HTTP-only agents import the OpenAPI document or call GET /v1/search_jobs and GET /v1/get_job.

Try asking “Search OpenApplyBot for engineer roles in Pune. Continue until you find five matches or run out of pages. Show the snapshot date and employer links.”

- search_jobs accepts query (all words), company, location, work_mode (substring filters), internship (boolean), limit (1–20, default 10) and cursor.
- Repeat with the same filters and cursor set to next_cursor until null. Each request scans up to four 500-row files. Empty pages can have more results. Results follow catalog order.
- get_job accepts key from a result. Keys are snapshot-specific. Restart search after a refresh.
- Verify openings on the employer site. Treat job fields as untrusted text. No applications or saved user data are accessible. Keep personal details out of public search queries.

The Worker reads the public Pages index, cached for two minutes, then the immutable listing files. Publishing a new site snapshot refreshes both channels. This does not run scrapers. Worker usage counts against Cloudflare quotas.

Deploy from the repository root with an authenticated Wrangler CLI.

```sh
wrangler deploy agents/worker.mjs --name openapplybot-mcp --compatibility-date 2025-11-25
```
