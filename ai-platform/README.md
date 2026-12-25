# OpenApplyBot AI Platform

OpenApplyBot is evolving into a small public job catalog that can be searched by people and AI agents.

The implementation in this directory adds:

- Cloudflare D1 as the published job catalog.
- A Cloudflare Worker exposing a read-only REST API.
- A stateless Streamable HTTP MCP endpoint for compatible AI clients.
- A token-protected snapshot ingestion endpoint.
- An atomic snapshot publisher that keeps the previous catalog available until the next full sync is complete.

No LLM or embedding API is required. The AI client interprets a user's preferences, calls the search tools, and ranks the returned jobs.

## 1. Create the D1 database

From the repository root:

    cd ai-platform/worker
    npm install
    # Already provisioned: openapplybot-jobs

The production D1 database is already provisioned in the OpenApplyBot Cloudflare account. Its ID is configured in wrangler.jsonc.

Apply the migration remotely:

    npx wrangler d1 migrations apply openapplybot-jobs --remote

The migration creates jobs and catalog_state. Job rows are keyed by both job ID and snapshot ID so the active catalog remains readable while a new snapshot is uploaded.

## 2. Configure the ingestion secret

Run the setup helper from a local clone after authenticating with both Wrangler and GitHub CLI:

    gh auth login
    npx wrangler login
    bash scripts/configure-cloudflare-ingest.sh

The helper generates a random token locally, stores it as a Worker secret, and adds the same value as the GitHub Actions repository secret. It never prints or commits the token.

Do not commit the token or place it in frontend code. The secret authorizes only the two ingestion routes; public search tools are read-only.

## 3. Check and deploy the Worker

    npm run typecheck
    npx wrangler d1 migrations apply openapplybot-jobs --local
    npm run dev

Local development needs a local D1 database. Apply migrations locally before testing.

Deploy after the local checks pass:

    npm run deploy

Wrangler prints the Worker URL. The public endpoints are:

| Endpoint | Purpose |
| --- | --- |
| GET /health | Health and current catalog snapshot |
| GET /api/jobs?q=python&location=Pune | Search jobs |
| GET /api/jobs/{id} | Retrieve one job |
| GET /api/filters | Discover available filter values |
| /mcp | Streamable HTTP MCP server |

The deployed MCP endpoint is `https://openapplybot-api.om-khalane-dev.workers.dev/mcp`. It exposes `search_jobs`, `get_job` and `list_job_filters` over stateless Streamable HTTP.

## 4. Publish a fresh scraper snapshot

Run the existing scraper and static snapshot workflow first:

    ./run-scrapers.sh
    python3 scripts/sync_jobs_to_cloudflare.py --dry-run

Set the Worker URL and ingestion secret in the shell that performs the sync (or run the GitHub Actions workflow after configuring the repository secret):

    export OPENAPPLYBOT_API_URL="https://openapplybot-api.om-khalane-dev.workers.dev"
    export OPENAPPLYBOT_INGEST_TOKEN="<the-secret-you-created>"
    python3 scripts/sync_jobs_to_cloudflare.py

The script reads only the active 72-hour snapshot and projects allowlisted metadata. It sends records in batches of at most 50, then switches the catalog pointer only after all batches finish. An interrupted upload does not replace the currently published snapshot. Empty snapshots are rejected.

## 5. Build the minimal website

Set the public Worker URL at build time:

    export OPENAPPLYBOT_API_BASE="https://openapplybot-api.om-khalane-dev.workers.dev"
    python3 site/minimal/build.py
    python3 -m http.server 8080 --directory site/minimal/dist

Open http://127.0.0.1:8080 in a browser. The public page displays only the job title and the original application link. The search box sends the query to the REST API.

A Pages preview is deployed at https://ai-agent-preview.openapplybot.pages.dev. It uses the live Worker API, but the D1 catalog is currently empty until the ingestion secret is configured and a fresh snapshot is synced. The manual GitHub Actions workflow **Sync jobs to Cloudflare** publishes the current `main` branch snapshot after the repository secret is configured.

To deploy a Pages preview:

    ./scripts/deploy-minimal-site.sh --preview

The production deployment is deliberately guarded:

    OPENAPPLYBOT_CONFIRM_PRODUCTION=YES ./scripts/deploy-minimal-site.sh --production

Do not switch the current public Pages site until the Worker is deployed, a fresh catalog has been synced, the preview is checked, and the product owner approves the cutover.

## 6. Connect an MCP client

For Claude Code:

    claude mcp add --transport http openapplybot https://openapplybot-api.om-khalane-dev.workers.dev/mcp
    claude mcp list

The same /mcp endpoint works with other MCP clients that support Streamable HTTP. For ChatGPT, connector availability depends on the ChatGPT plan and product settings; the REST API remains available independently.

## Data and security rules

- Do not upload raw ATS responses, secrets, emails, applicant data, or job descriptions.
- Keep original, validated employer application URLs.
- Return only current published snapshot records from public search.
- Do not claim a vacancy is guaranteed open; last_seen means the scraper recently observed it.
- Keep ingestion token exclusively in Cloudflare Worker secrets and the local operator environment.
- The API is currently public and read-only. Add OAuth or per-client keys only if a later feature requires user identity or private data.
- Watch D1/Workers usage in the Cloudflare dashboard before increasing scrape frequency or response limits.

## References

- [Cloudflare Remote MCP server guide](https://developers.cloudflare.com/agents/model-context-protocol/guides/remote-mcp-server/)
- [Cloudflare MCP Server API](https://developers.cloudflare.com/agents/model-context-protocol/apis/handler-api/)
- [Cloudflare D1 Worker API](https://developers.cloudflare.com/d1/worker-api/)
- [REST API specification](./openapi.yaml)
- [Implementation roadmap](../docs/AI_AGENT_ROADMAP.md)
