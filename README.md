<div align="center">

<a href="https://openapplybot.pages.dev/">
  <img src="site/assets/brand/horizontal-primary.svg#gh-light-mode-only" alt="OpenApplyBot" width="320">
  <img src="site/assets/brand/horizontal-reverse.svg#gh-dark-mode-only" alt="OpenApplyBot" width="320">
</a>

# Find your next job in plain English.

**Search a large public job catalog yourself — or connect your AI assistant and let it search for you.**

Discover opportunities and apply directly on the employer's website. Free to search. Read-only APIs. Open source.

[**Search jobs**](https://openapplybot.pages.dev/jobs/) · [**Find internships**](https://openapplybot.pages.dev/jobs/internships/) · [**Connect an AI assistant**](https://openapplybot.pages.dev/setup/) · [**Browse the catalog**](https://openapplybot.pages.dev/)

[![CI](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml)
[![License: AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-6246F5)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/OpenApplyBot/jobs?style=flat)](https://github.com/OpenApplyBot/jobs/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/OpenApplyBot/jobs)](https://github.com/OpenApplyBot/jobs/issues)

<a href="https://openapplybot.pages.dev/"><img src="site/assets/brand/github-social-preview.png" alt="OpenApplyBot — Find jobs in plain English and apply directly" width="900"></a>

</div>

## What is OpenApplyBot?

OpenApplyBot is a public job-search catalog built for people and AI assistants. Search by role, skills, employer or location, explore job and internship listings, and follow the original employer application link.

You can use the website directly or connect a compatible AI client through the public, read-only Model Context Protocol (MCP) server or REST API. OpenApplyBot provides the job catalog; your assistant interprets your preferences and helps find relevant results.

## Catalog snapshot

<sub>Figures displayed on the live website; catalog values change as new snapshots are published.</sub>

| Catalog metric | Published value |
| --- | ---: |
| Indexed job listings | **347,432** |
| Company profiles including employers without listings | [Live directory](https://openapplybot.pages.dev/jobs/companies/) |
| Countries represented in mapped listings | **110** |
| Listings with identifiable country data | **51,341** |
| Catalog snapshot shown on website | **29 December 2026** |

The mapped-country breakdown from 26 December covers listings with identifiable country data, not the entire catalog. Counts and coverage can change after a refresh. A listing is an observed record, not a guarantee that the employer is still accepting applications; always verify the original posting.

## Search and explore

| Destination | What you'll find |
| --- | --- |
| [All jobs](https://openapplybot.pages.dev/jobs/) | Search the public catalog by role, skills, company and location. |
| [Internships](https://openapplybot.pages.dev/jobs/internships/) | Discover internship opportunities. |
| [Remote jobs](https://openapplybot.pages.dev/jobs/remote/) | Explore remote opportunities. |
| [Companies](https://openapplybot.pages.dev/jobs/companies/) | Search company profiles by name, country and job availability. |
| [Coverage](https://openapplybot.pages.dev/coverage/) | Explore catalog and source coverage. |
| [Locations](https://openapplybot.pages.dev/locations/) | Browse jobs by geography. |
| [AI assistants](https://openapplybot.pages.dev/ai/) | Learn about AI-powered job discovery. |
| [Setup guide](https://openapplybot.pages.dev/setup/) | Connect ChatGPT, Claude, Cursor, n8n and other compatible clients. |
| [REST API](https://openapplybot.pages.dev/api/) | Integrate public job search into your own tools. |

## Connect your AI assistant

<badge>Public · Read-only · No API key required</badge>

The MCP server exposes job-search tools to compatible assistants. It uses Streamable HTTP.

**MCP endpoint**

```text
https://openapplybot-mcp.om-khalane-dev.workers.dev/mcp
```

Available MCP tools:

- `search_jobs` — search listings using role, keyword and supported filters.
- `get_job` — retrieve a listing and its employer application link.

### Supported connection examples

- [ChatGPT setup](https://openapplybot.pages.dev/setup/#chatgpt)
- [Claude setup](https://openapplybot.pages.dev/setup/#claude)
- [Claude Code setup](https://openapplybot.pages.dev/setup/#claude-code)
- [Cursor setup](https://openapplybot.pages.dev/setup/#cursor)
- [Gemini CLI setup](https://openapplybot.pages.dev/setup/#gemini-cli)
- [VS Code setup](https://openapplybot.pages.dev/setup/#vs-code)
- [n8n setup](https://openapplybot.pages.dev/setup/#n8n)
- [Python, curl and Postman examples](https://openapplybot.pages.dev/setup/)

For Claude Code, for example:

```bash
claude mcp add --transport http openapplybot https://openapplybot-mcp.om-khalane-dev.workers.dev/mcp
```

In ChatGPT, create a custom app/connector if your account or workspace supports it, use the MCP URL above and select no authentication. Follow the [current setup guide](https://openapplybot.pages.dev/setup/) for client-specific instructions; availability and setup options vary by client and account.

### REST API

Search the public catalog without an API key:

```bash
curl "https://openapplybot-mcp.om-khalane-dev.workers.dev/v1/search_jobs?query=engineer&limit=3"
```

The response includes matching jobs and a `next_cursor` when more results are available. Pass that cursor with the same search to continue pagination.

The public API also provides job lookup and health information. See the [REST API guide](https://openapplybot.pages.dev/api/) and [setup examples](https://openapplybot.pages.dev/setup/).

## How it works

```mermaid
flowchart TD
    A[Employer career sites and public ATS sources] --> B[Collection and validation]
    B --> C[(Normalized job catalog)]
    C --> D[Website search]
    C --> E[Read-only REST API]
    C --> F[Read-only MCP server]
    D --> G[Original employer application page]
    E --> H[Developer tools and workflows]
    F --> I[ChatGPT, Claude, Cursor and other AI clients]
```

- **One catalog:** the website, REST API and MCP server expose the same public job-search data.
- **Employer applications:** users follow the original employer application URL.
- **AI-friendly:** compatible assistants can search the catalog through MCP tools.
- **Read-only discovery:** public search does not require a user account or API key.
- **Free-tier-first infrastructure:** the project is designed to operate within Cloudflare's free-tier constraints.

## Run the project locally

### Requirements

- Git
- Python 3.12+
- Python virtual environments
- `flock` on Linux (provided by `util-linux`)

Node.js/npm is needed for browser tests and Wrangler-based deployment.

### Start a local preview

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
./run-local-preview.sh
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080/).

The local preview uses the snapshot available in your checkout. It may differ from the live catalog if the local data has not been refreshed.

### Audit, collect and validate

```bash
# Read-only audit of selected sources; does not update the local database.
./run-scrapers.sh --audit --sources openai,anthropic --workers 2 --retries 0

# Collect selected sources and build locally.
./run-scrapers.sh --sources openai,anthropic

# Validate the generated site without deploying.
./deploy-cloudflare.sh --check
```

Use `./run-scrapers.sh` for the configured full collection run. Begin with a small source selection, review the results and respect each source's terms, access restrictions and rate limits.

### Run checks

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r site/requirements.txt
python3 -m unittest discover -s site/tests -v
python3 site/build.py
python3 scripts/seo_audit.py
python3 scripts/deploy_preflight.py
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for browser tests and contribution requirements.

## Brand assets

The repository includes the current OpenApplyBot brand artwork and export formats:

| Asset | File |
| --- | --- |
| Primary horizontal logo | [horizontal-primary.svg](site/assets/brand/horizontal-primary.svg) |
| Reverse horizontal logo | [horizontal-reverse.svg](site/assets/brand/horizontal-reverse.svg) |
| Primary symbol | [symbol-primary.svg](site/assets/brand/symbol-primary.svg) |
| Reverse symbol | [symbol-reverse.svg](site/assets/brand/symbol-reverse.svg) |
| App icon | [app-icon-violet.png](site/assets/brand/app-icon-violet.png) |
| Favicon | [favicon.svg](site/assets/brand/favicon.svg) |
| GitHub social preview | [github-social-preview.png](site/assets/brand/github-social-preview.png) |
| Default social artwork | [og-default-dark.png](site/assets/brand/og-default-dark.png) · [og-default-light.png](site/assets/brand/og-default-light.png) |
| Companies social artwork | [companies-og.png](site/assets/brand/companies-og.png) |
| Internship social artwork | [internships-og.png](site/assets/brand/internships-og.png) |

See the [online press and brand kit](https://openapplybot.pages.dev/press/) or [source brand kit](site/brand-kit/) for additional formats and usage information.

## Repository structure

| Path | Purpose |
| --- | --- |
| `site/` | Static website, search experience, build pipeline, tests and brand assets. |
| `backend/` | Employer and ATS collection adapters and optional legacy API. |
| `data/` | Committed public seed data and sanitized reports; active local snapshots are not committed. |
| `scripts/` | Collection, validation, archive, sync and deployment utilities. |
| `ai-platform/` | Cloudflare Worker, REST/MCP service and catalog integration. |
| `docs/` | Architecture, AI-agent roadmap, source coverage and operator documentation. |
| `extension/` | Browser search launcher. |
| `frontend/` | Legacy React development interface. |

## Data quality, privacy and limitations

- Listings are observations, **not a guarantee that a vacancy is still open**. Confirm availability, eligibility, compensation and application requirements on the employer's website.
- Search results and source coverage depend on the latest successfully published catalog snapshot.
- Empty scraper results, upstream timeouts or rate limits do not prove that an employer has no open roles.
- Only collect and publish information that the source permits. Do not bypass authentication, access controls or anti-abuse protections.
- The MCP and REST interfaces are read-only discovery services. OpenApplyBot does not submit applications on your behalf.
- Avoid sharing sensitive personal information in search prompts or third-party AI conversations.

Read the [privacy notice](https://openapplybot.pages.dev/privacy/), [NOTICE.md](NOTICE.md), [scraper repair log](SCRAPER_REPAIR_LOG.md), [AI-agent roadmap](docs/AI_AGENT_ROADMAP.md) and [deployment guide](docs/STATIC_LAUNCH.md).

## Contributing

Contributions that improve source reliability, job-link quality, search relevance, MCP/REST integrations, accessibility, documentation and tests are welcome.

1. Read [CONTRIBUTING.md](CONTRIBUTING.md).
2. Search existing issues before starting substantial work.
3. Work in a focused branch and include test evidence.
4. Never commit credentials, local databases, private raw responses or personal data.

- [Report a bug](https://github.com/OpenApplyBot/jobs/issues/new?template=bug_report.md)
- [Suggest a feature](https://github.com/OpenApplyBot/jobs/issues/new?template=feature_request.md)
- [Report a source or listing correction](https://github.com/OpenApplyBot/jobs/issues/new?template=source_correction.md)
- [Report a security issue](SECURITY.md)

## Deployment

The production website is hosted on Cloudflare Pages. The public REST and MCP services run separately from the static website. Data collection, catalog ingestion and production publishing are controlled workflows; do not deploy until the snapshot, representative employer links and preview have been checked.

See [docs/STATIC_LAUNCH.md](docs/STATIC_LAUNCH.md) and the [AI-agent roadmap](docs/AI_AGENT_ROADMAP.md) for implementation and operator details.

## License

The original project software is licensed under [GNU AGPL-3.0-only](LICENSE). Third-party dependencies, employer content and brand assets may have separate rights and terms; see [NOTICE.md](NOTICE.md). OpenApplyBot is an independent project and is not affiliated with the employers whose public listings it indexes.

---

<div align="center">

[Website](https://openapplybot.pages.dev/) · [Jobs](https://openapplybot.pages.dev/jobs/) · [AI setup](https://openapplybot.pages.dev/setup/) · [REST API](https://openapplybot.pages.dev/api/) · [Press kit](https://openapplybot.pages.dev/press/) · [RSS](https://openapplybot.pages.dev/feed.xml)

**Find jobs in plain English. Let your AI assistant search. Apply directly.**

</div>
