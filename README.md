<div align="center">

<img src="site/assets/brand/horizontal-primary.svg#gh-light-mode-only" alt="OpenApplyBot" width="320">
<img src="site/assets/brand/horizontal-reverse.svg#gh-dark-mode-only" alt="OpenApplyBot" width="320">

# Find your next opportunity.

**Employer-direct job discovery, internships and application tracking.**

[Explore jobs](https://openapplybot.pages.dev/jobs/) · [Internships](https://openapplybot.pages.dev/jobs/internships/) · [Application tracker](https://openapplybot.pages.dev/jobs/tracker/) · [Press kit](https://openapplybot.pages.dev/press/)

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-6246F5)](LICENSE)
[![CI](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml/badge.svg)](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml)
[![Website](https://img.shields.io/badge/website-openapplybot.pages.dev-4338CA)](https://openapplybot.pages.dev/)

</div>

[![OpenApplyBot promotional artwork — not a product screenshot](site/assets/brand/github-social-preview.png)](https://openapplybot.pages.dev/)

## Discover opportunities, not another application portal

OpenApplyBot brings recently observed public vacancies from monitored employer career sites into a searchable website. Search for a role, explore companies, save opportunities and organize applications on your device. Apply directly through the original employer listing.

No mandatory account, paid AI API or production application database is required for the public website.

## Explore

| Feature | What you can do |
| --- | --- |
| [Job discovery](https://openapplybot.pages.dev/jobs/) | Search titles, skills and companies; filter by location, experience, employment type and workplace. |
| [Internships](https://openapplybot.pages.dev/jobs/internships/) | Explore internship-specific results and student-friendly collections. |
| [Companies](https://openapplybot.pages.dev/jobs/companies/) | Browse monitored employers and their recently observed opportunities. |
| [Application tracker](https://openapplybot.pages.dev/jobs/tracker/) | Organize applications across stages, add notes and follow-up dates, and export or restore a local backup. |
| [Career tools](https://openapplybot.pages.dev/jobs/tools/) | Compare resume keywords and estimate gross or take-home compensation using local tools. |
| [Hiring insights](https://openapplybot.pages.dev/jobs/insights/) | Explore snapshot statistics for monitored sources, not the entire labor market. |
| [Alerts & feeds](https://openapplybot.pages.dev/jobs/alerts/) | Subscribe to RSS feeds and revisit saved searches or watched companies. |

Try the [interactive demo](https://openapplybot.pages.dev/jobs/demo/) with five clearly labeled fictional jobs. Demo data stays separate from real listings.

## How it works

```mermaid
flowchart LR
    A[Employer careers / ATS] --> B[Local Python scrapers]
    B --> C[(Local SQLite)]
    C --> D[Public job snapshots and reports]
    D --> E[Static site generator]
    E --> F[Cloudflare Pages]
    F --> G[Browser search and tracker]
    E --> H[Sitemaps and RSS]
```

The static production architecture separates scraping from delivery. Scrapers run on an operator's computer; public metadata is published as versioned snapshots. Browser search uses a Web Worker for keyword matching. Content-hashed assets help prevent mixed-version caches. The optional legacy backend and React frontend are retained for development, not required for public static hosting.

## Run locally

Requirements: Git, Python 3.12+ and a virtual environment. Node.js and npm are needed for browser tests or Wrangler deployments, not for the basic local preview.

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r site/requirements.txt
python3 site/build.py
python3 -m http.server 8080 --directory site/dist
```

Open [localhost:8080](http://localhost:8080/) or [the local demo](http://localhost:8080/jobs/demo/). The existing snapshot may age out; a local scrape refreshes it.

```bash
# Run a small local scrape first; inspect results before publishing.
bash run-scrapers.sh --sources openai,anthropic

# Validate the site without uploading.
python3 -m unittest discover -s site/tests -v
python3 scripts/seo_audit.py
bash deploy-cloudflare.sh --check
```

Deploy only to a Pages project you control, using your own credentials and appropriate project/domain configuration. See the [deployment guide](docs/STATIC_LAUNCH.md) and [operator setup](docs/GROWTH_SETUP.md).

## Repository

| Path | Purpose |
| --- | --- |
| `site/` | Static website, search worker, UI, SEO generator and tests |
| `backend/` | Employer scrapers, adapters and optional legacy API |
| `data/` | Public snapshots, sanitized scraping reports and curated collections |
| `scripts/` | Local scraping, deployment, validation and publishing utilities |
| `extension/` | Basic unpacked browser search launcher |
| `site/brand-kit/` | Brand guidelines and press resources |
| `frontend/` | Legacy React development interface |

## Data, freshness and privacy

Listings are observations, not guarantees of active vacancies. Check availability, compensation and eligibility with the original employer. Missing information is not inferred as a qualification. Employer descriptions are published only through the documented authorization workflow. Public snapshots are not a blanket license to republish third-party content.

The tracker uses browser storage. Optional public-page advertising and analytics are described in the [privacy notice](https://openapplybot.pages.dev/privacy/). Do not store sensitive personal details in application notes. No sponsored ranking is enabled.

## Contribute

Help improve adapters, data quality, accessibility, search and documentation. Read [CONTRIBUTING.md](CONTRIBUTING.md), report [bugs or source suggestions](https://github.com/OpenApplyBot/jobs/issues/new/choose), or follow [SECURITY.md](SECURITY.md) to report a vulnerability privately.

## License

Original project software is licensed under the [GNU Affero General Public License, version 3 only (AGPL-3.0-only)](LICENSE). Covered modifications and redistribution must comply with its terms, including the source-offer requirement for modified network-accessible versions. Third-party components retain their own terms.

The [NOTICE](NOTICE.md) explains the scope of the software license, employer content and brand identity. The [press kit](https://openapplybot.pages.dev/press/) provides media assets, not a grant of trademark rights.

---

<div align="center">

[Website](https://openapplybot.pages.dev/) · [GitHub](https://github.com/OpenApplyBot/jobs) · [RSS](https://openapplybot.pages.dev/feed.xml) · [Sitemap](https://openapplybot.pages.dev/sitemap.xml) · [Media & sponsorship](mailto:openapplybot@gmail.com)

Independent job discovery. Apply directly with employers.

</div>

## Local operator workflow

```bash
./run-scrapers.sh
./run-local-preview.sh
./deploy-cloudflare.sh --check
./deploy-cloudflare.sh
```

Capacity checks run before and after scraping (default 1,000,000 records or 2 GB). A rollover archives public metadata in dated JSONL parts under `data/history`, pushes bounded commits and verifies the remote before installing a new SQLite database. The previous DB is retained locally. Large active snapshots stay local in `data/active` and are deployed directly, not committed to GitHub. Large browser snapshots use global static trigram-to-shard indexes, exact keyword matching, paginated results and bounded shard caching. Broad searches may still need to scan many shards; the million-row benchmark remains pending. Logs are under `~/.local/share/openapplybot/logs`. GitHub history is finite; monitor repository size.

Use `./run-scrapers.sh --audit` for a live source-by-source diagnostic; an empty response is not proof of closure. Pages asset capacity failures during scrape also trigger verified archive rollover. Transient network, authentication, and monthly deployment quota failures do not cause a reset. `OPENAPPLY_GIT_BUDGET_BYTES` is a conservative local repository guard (4 GB default), not an account quota. Legacy Docker reset launchers are removed; optional development Compose remains available directly.

The static catalog index uses exact substring matching with synonyms and Boolean groups on large snapshots, while smaller snapshots retain fuzzy matching. CI includes a synthetic one-million-record index benchmark (not a full two-gigabyte deployment test). A successful unchanged build can be reused for up to 15 minutes. Run `python3 scripts/benchmark_catalog.py` locally for index metrics. Large CSV exports are explicitly page-scoped.

Production-equivalent audit: `./run-scrapers.sh --audit` checks every source using the same projection as ingestion and never modifies the database. `./run-scrapers.sh --audit --failed-only` checks sources that did not pass the last scrape. SQLite performs disk-backed duplicate removal; public snapshots and collection exports are streamed rather than collecting all records in Python. The static page generator still loads its active metadata for page rendering, so test full build memory on the target laptop.
