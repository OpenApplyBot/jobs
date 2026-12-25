# OpenApplyBot — AI Job Search Roadmap

**Product direction:** OpenApplyBot is a public job data service for people and AI agents. The website is intentionally minimal: job title + original apply link. Search and matching metadata stays in the database and is exposed to agents through REST and MCP.

**Primary constraint:** ship on the Cloudflare free tier first. Do not introduce paid LLM APIs, embeddings, hosted vector databases, Redis, PostgreSQL, logins, or user accounts for the MVP.

## Product principles

1. Employer-direct application links only.
2. One normalized job catalog shared by the website, REST API, and MCP.
3. The AI agent understands preferences and ranks jobs; OpenApplyBot supplies verified metadata.
4. Public search is read-only and does not need an account.
5. Preserve the previous catalog until a complete new snapshot has been ingested.
6. Freshness means recently observed, not a guarantee that an employer still accepts applications.
7. Never publish raw ATS payloads, applicant data, credentials, or unauthorized descriptions.

## Implementation status

### Foundation — added on feat/ai-agent-job-search

- [x] Cloudflare D1 migration for a compact normalized job catalog.
- [x] Snapshot-aware D1 schema so the active snapshot remains available during an upload.
- [x] Cloudflare Worker with public REST search, job lookup, filters, and health endpoints.
- [x] Stateless Streamable HTTP MCP endpoint using stateless Streamable HTTP.
- [x] MCP tools: search_jobs, get_job, and list_job_filters.
- [x] Token-protected ingestion endpoints with URL and field validation.
- [x] Python sync utility that reads the existing active snapshot and uploads allowlisted metadata.
- [x] Minimal static website that renders only job title and Apply link.
- [x] Preview/production deployment script with explicit production guard.
- [x] REST OpenAPI specification and operator setup guide.
- [x] Pass TypeScript type-check against the pinned toolchain.
- [x] Apply D1 schema remotely and pass live Worker health/MCP initialize/tools-list smoke checks.\n- [ ] Verify REST/MCP search with seeded job records.
- [x] Build the minimal website in CI and deploy a Pages preview.\n- [ ] Verify the preview on desktop/mobile.
- [x] Provision D1 and deploy the REST/MCP Worker in the OpenApplyBot Cloudflare account.
- [ ] Add INGEST_TOKEN to Worker secrets and GitHub Actions using scripts/configure-cloudflare-ingest.sh; then run a dry-run sync.
- [ ] Sync a fresh production snapshot and verify representative application links.
- [x] Deploy minimal Pages preview at https://ai-agent-preview.openapplybot.pages.dev.\n- [ ] Populate the preview with a fresh job snapshot and get sign-off before production cutover.

The D1 database and Worker have now been provisioned in the OpenApplyBot Cloudflare account. The public API URL is https://openapplybot-api.om-khalane-dev.workers.dev. Ingestion remains locked until the operator runs the secure secret setup script and syncs a fresh snapshot.

## Phase 1 — Minimal website cutover

**Goal:** one focused public experience, not a general job-management application.

- [ ] Use site/minimal/ as the production website build.
- [ ] Display only job title and original Apply link for each result.
- [ ] Keep a single keyword search input and simple pagination.
- [ ] Remove old tracker, resume tools, alerts, company pages, calculators, analytics dashboards, and other feature navigation from the production experience.
- [ ] Keep the legacy implementation available in Git history until the minimal experience is validated.
- [ ] Confirm public privacy, source attribution, freshness wording, and contact links.
- [ ] Verify the old production site can be restored from the previous Pages deployment.

**Acceptance criteria:** the preview renders only job title and Apply link, points to the deployed REST API, and has no old product features. Search needs a populated catalog before final sign-off.

## Phase 2 — D1 catalog and ingestion

**Goal:** keep the remote AI-search catalog synchronized with the existing Python pipeline.

- [x] Create the D1 database using ai-platform/worker/wrangler.jsonc.
- [x] Apply the D1 schema (tables and indexes) remotely.
- [ ] Configure INGEST_TOKEN as a Worker secret and GitHub Actions secret.
- [ ] Run scripts/sync_jobs_to_cloudflare.py --dry-run.
- [ ] Upload in batches of at most 50 records.
- [ ] Publish a new snapshot only after every batch succeeds.
- [ ] Add a scheduled operator workflow only after a reliable, authorized scrape schedule exists.
- [ ] Alert the operator on stale catalogs and failed uploads without exposing private logs.

**Acceptance criteria:** a failed/incomplete upload never replaces the active snapshot; empty or stale scraper results cannot silently wipe the public catalog; repeated jobs update cleanly.

## Phase 3 — REST API

**Goal:** support non-MCP developers and integrations.

- [ ] Publish the OpenAPI specification with the deployed Worker URL.
- [ ] Maintain /api/jobs, /api/jobs/{id}, /api/filters, and /health.
- [ ] Add query examples and pagination documentation.
- [ ] Keep a hard response limit of 50 jobs.
- [ ] Add rate limiting/abuse controls based on observed use and free-tier budgets.
- [ ] Monitor Workers requests, CPU and D1 reads/writes.
- [ ] Consider API keys only if usage analytics show a need; public read-only discovery should remain open.

**Acceptance criteria:** documented endpoints return stable JSON, pagination does not duplicate or skip records, and abusive traffic can be contained without taking down ingestion.

## Phase 4 — MCP and AI-agent compatibility

**Goal:** one integration point that works with compatible AI clients.

- [ ] Test the MCP endpoint with MCP Inspector.
- [ ] Verify search_jobs handles skills, role keywords, location, internship, remote, and experience preferences.
- [ ] Verify get_job returns the canonical employer URL.
- [ ] Verify list_job_filters reflects the active snapshot.
- [ ] Test with Claude Code/Desktop and another independent MCP client.
- [ ] Document ChatGPT custom MCP limitations separately from API availability.
- [ ] Add integration examples for agent developers.
- [ ] Add a public MCP registry listing after endpoint stability and security review.

**Acceptance criteria:** an agent can ask natural-language job questions, translate them to tool filters, retrieve suitable listings, and return original apply links without an OpenApplyBot-owned LLM.

## Phase 5 — Search quality and reliability

**Goal:** increase relevance without paid AI infrastructure.

- [ ] Improve exact phrase, token, and skill matching.
- [ ] Add deterministic relevance scoring for title/skill overlap.
- [ ] Add company/location/role synonym dictionaries where supported by data.
- [ ] Measure false positives, stale-link rate, duplicate rate, and empty-result rate.
- [ ] Consider SQLite FTS5 or a small precomputed search index if LIKE queries become too slow.
- [ ] Add automated URL-health sampling with careful rate limits and source permissions.
- [ ] Add integration tests for pagination, snapshot switching, ingestion validation, and CORS.

**Acceptance criteria:** relevance and freshness are measured from actual catalog behavior; matching improvements remain deterministic and provider-independent.

## Phase 6 — Optional future capabilities

Only start these after the public catalog, REST API, and MCP server are stable.

- [ ] User-specific saved preferences (requires an account/privacy decision).
- [ ] Personalized alerts (requires opt-in delivery and abuse controls).
- [ ] Optional vector search only if measured keyword search is inadequate and a free sustainable storage/index option is available.
- [ ] Provider-specific setup guides for ChatGPT, Claude, Cursor, VS Code, and other MCP clients.
- [ ] API usage tiers only if the free-tier public service becomes unsustainable.

Not in scope for the first release: automatic applications, resume uploads, job-description mirroring, paid LLM calls, AI chat UI, social feeds, or application tracking.

## Suggested release milestones

| Milestone | Deliverable | Exit condition |
| --- | --- | --- |
| M0 — Foundation | Worker, D1 schema, sync script, minimal site | Local build/type-check and migration pass |
| M1 — Private preview | Worker deployed, catalog synced, Pages preview | Search and MCP inspector tests pass |
| M2 — Public MVP | Minimal website + public REST + MCP | Fresh data, link validation, basic abuse controls |
| M3 — Agent ecosystem | Client guides and MCP registry | Two independent MCP clients pass |
| M4 — Scale | Search quality, monitoring, source coverage | Metrics justify each added capability |

## Operator checklist

Before every production release:

- [ ] Scrape completed successfully and the active 72-hour snapshot is populated.
- [ ] Dry-run sync passed.
- [ ] D1 sync completed and GET /health reports a current snapshot.
- [ ] Sample jobs open the correct employer application pages.
- [ ] REST search and MCP tool calls both pass.
- [ ] Pages preview renders only title and Apply link.
- [ ] No secrets or raw ATS payloads appear in Git, browser code, logs, or public responses.
- [ ] Cloudflare free-tier usage is within current account limits.
- [ ] Previous production deployment is available for rollback.
