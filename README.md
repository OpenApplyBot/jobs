<div align="center">

<a href="https://openapplybot.pages.dev/">
  <img src="site/assets/brand/horizontal-primary.svg#gh-light-mode-only" alt="OpenApplyBot" width="300">
  <img src="site/assets/brand/horizontal-reverse.svg#gh-dark-mode-only" alt="OpenApplyBot" width="300">
</a>

# Find your next opportunity.

**Discover jobs and internships directly from employer career sites.**<br>
Search, save and track your applications in one place. Free to browse. Open source.

[**Explore jobs →**](https://openapplybot.pages.dev/jobs/) · [Find internships](https://openapplybot.pages.dev/jobs/internships/) · [Try the demo](https://openapplybot.pages.dev/jobs/demo/)

[![CI](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-6246F5)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/OpenApplyBot/jobs?style=flat)](https://github.com/OpenApplyBot/jobs/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/OpenApplyBot/jobs)](https://github.com/OpenApplyBot/jobs/issues)

<a href="https://openapplybot.pages.dev/"><img src="site/assets/brand/github-social-preview.png" alt="OpenApplyBot brand artwork — Discover, Apply, Track" width="900"></a>

</div>

## Why OpenApplyBot?

Job hunting often means opening dozens of career sites, repeating the same searches and losing track of applications. OpenApplyBot brings recently observed vacancies into a single searchable workspace and sends you to the original employer to apply.

- **Employer-direct discovery:** find jobs through official career sites and public applicant tracking systems.
- **No mandatory account:** browse public listings without signing in.
- **Local-first tracking:** organize applications and notes in your browser, with backup and restore.
- **Transparent data:** check the original listing, source information and observation dates.
- **Open source:** inspect the implementation, report issues and help improve coverage.

## Explore the product

| Workspace | What you can do |
| --- | --- |
| [Jobs](https://openapplybot.pages.dev/jobs/) | Search by title, skills or company; filter by location, experience, employment type and work mode. |
| [Internships](https://openapplybot.pages.dev/jobs/internships/) | Discover internships and student-friendly opportunities. |
| [Companies](https://openapplybot.pages.dev/jobs/companies/) | Explore monitored employers and recently observed listings. |
| [Application tracker](https://openapplybot.pages.dev/jobs/tracker/) | Save opportunities, organize application stages, notes and follow-ups. |
| [Career tools](https://openapplybot.pages.dev/jobs/tools/) | Compare resume keywords and estimate compensation using local tools. |
| [Hiring insights](https://openapplybot.pages.dev/jobs/insights/) | Understand the monitored catalog through snapshot statistics. |
| [Alerts & feeds](https://openapplybot.pages.dev/jobs/alerts/) | Revisit saved searches, watched companies and RSS feeds. |

The [interactive demo](https://openapplybot.pages.dev/jobs/demo/) uses clearly labeled fictional listings, separate from live job data.

## How it works

```mermaid
flowchart LR
    A[Employer career sites / ATS] --> B[Local Python scrapers]
    B --> C[(SQLite)]
    C --> D[Public metadata snapshots]
    D --> E[Static site generator]
    E --> F[Cloudflare Pages]
    F --> G[Browser search and tracker]
    E --> H[Sitemaps and RSS]
```

Collection and delivery are separate. Python adapters gather public metadata; SQLite maintains the local catalog. The site generator builds versioned static pages and search indexes. Browser workers perform search without a production application database. The legacy API and React frontend remain available for development, but are not required for static hosting.

## Getting started

**Requirements:** Git, Python 3.12+, a Python virtual environment and, on Linux, `flock` (util-linux). Node.js is needed for browser testing or Wrangler deployment, not for the basic static preview.

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
./run-local-preview.sh
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080/). The preview uses the available snapshot; a stale seed may show fewer listings.

### Refresh and validate data

```bash
# Read-only audit of selected sources; does not update the database.
./run-scrapers.sh --audit --sources openai,anthropic --workers 2 --retries 0

# Collect and build locally, without deployment.
./run-scrapers.sh --sources openai,anthropic

# Validate the build before publishing.
./deploy-cloudflare.sh --check
```

Use `./run-scrapers.sh` for a complete collection run. To publish, use `./deploy-cloudflare.sh` only with an authorized Pages account. See the [operator and deployment guide](docs/STATIC_LAUNCH.md) for Git-connected builds, archive behavior and safeguards.

### Project structure

| Directory | Purpose |
| --- | --- |
| [site/](site/) | Static generator, browser UI, search indexes, tests and brand assets |
| [backend/](backend/) | Employer and ATS adapters, optional legacy API |
| [data/](data/) | Committed public seed and sanitized reports; active snapshots stay local |
| [scripts/](scripts/) | Operator commands, audits, archive management and publishing |
| [docs/](docs/) | Architecture, source coverage and launch documentation |
| [extension/](extension/) | Unpacked browser search launcher |
| [frontend/](frontend/) | Legacy React development interface |

## Data quality, privacy and limits

OpenApplyBot is an independent discovery tool, not an employer, recruiter or automated application service. Listings are observations, not a guarantee of an active vacancy. Always check compensation, eligibility and availability on the original employer site. Empty results, upstream rate limits and timeouts are not evidence that jobs have closed.

Application tracking uses browser storage. Back up important records and avoid storing sensitive information in notes. See our [privacy notice](https://openapplybot.pages.dev/privacy/) and [data and licensing notice](NOTICE.md).

The catalog targets up to one million records or 2 GB before a verified Git archive rollover, subject to hosting and repository limits. A synthetic million-record index benchmark is included in CI; a full two-gigabyte deployment has not been validated. Not every monitored source is live-verified. See the [scraper repair log](SCRAPER_REPAIR_LOG.md) and [deployment guide](docs/STATIC_LAUNCH.md).

## Contributing

Help make job discovery more accessible and reliable.

- [Report a bug](https://github.com/OpenApplyBot/jobs/issues/new?template=bug_report.md) or [suggest a feature](https://github.com/OpenApplyBot/jobs/issues/new?template=feature_request.md).
- [Report an incorrect source or listing](https://github.com/OpenApplyBot/jobs/issues/new?template=source_correction.md).
- Read the [contribution guide](CONTRIBUTING.md) for setup, tests and source-quality requirements.
- Report security concerns privately using [SECURITY.md](SECURITY.md).

If you find OpenApplyBot useful, consider starring the repository or sharing it with someone looking for their next role.

## License

The original project software is licensed under [AGPL-3.0-only](LICENSE). Third-party dependencies, employer content and brand materials have separate rights and terms; see [NOTICE.md](NOTICE.md). OpenApplyBot is not affiliated with indexed employers.

---

<div align="center">

[Website](https://openapplybot.pages.dev/) · [Press & brand kit](https://openapplybot.pages.dev/press/) · [RSS](https://openapplybot.pages.dev/feed.xml) · [Contact](mailto:openapplybot@gmail.com)

**Discover. Apply. Track.**

</div>
