<div align="center">

<a href="https://openapplybot.pages.dev/">
  <img src="site/assets/brand/horizontal-primary.svg#gh-light-mode-only" alt="OpenApplyBot" width="300">
  <img src="site/assets/brand/horizontal-reverse.svg#gh-dark-mode-only" alt="OpenApplyBot" width="300">
</a>

# Find your next opportunity.

**A simple, open-source way to discover jobs and internships from employer career sites.**

Search opportunities, review the original listing, and apply directly with the employer.

[**Browse jobs**](https://openapplybot.pages.dev/jobs/) · [**Explore internships**](https://openapplybot.pages.dev/jobs/internships/) · [**View the website**](https://openapplybot.pages.dev/)

[![CI](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/OpenApplyBot/jobs/actions/workflows/ci.yml)
[![License: AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-6246F5)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/OpenApplyBot/jobs?style=flat)](https://github.com/OpenApplyBot/jobs/stargazers)
[![GitHub issues](https://img.shields.io/github/issues/OpenApplyBot/jobs)](https://github.com/OpenApplyBot/jobs/issues)

<a href="https://openapplybot.pages.dev/"><img src="site/assets/brand/github-social-preview.png" alt="OpenApplyBot — Discover, Apply, Track" width="900"></a>

</div>

## What is OpenApplyBot?

OpenApplyBot collects publicly available job and internship listings from monitored employer career pages and applicant-tracking systems (ATS). It brings those opportunities into one searchable catalog while preserving the link to the original employer listing.

The goal is straightforward: **discover a role, check the source, and apply directly.**

- **Employer-direct links:** applications stay on the employer's official career site.
- **Searchable discovery:** find opportunities by role, skills, company and available filters.
- **Freshness-aware listings:** records include source and observation information so users can verify the original posting.
- **Free to browse:** no account is required to explore public listings.
- **Open source:** the collection and website code can be inspected and improved by the community.

OpenApplyBot is an independent discovery project. It is not an employer, recruiter, or automated application service.

## Explore OpenApplyBot

| Area | Purpose |
| --- | --- |
| [Jobs](https://openapplybot.pages.dev/jobs/) | Search employer-posted roles and open the original application link. |
| [Internships](https://openapplybot.pages.dev/jobs/internships/) | Find internship and student opportunities. |
| [Companies](https://openapplybot.pages.dev/jobs/companies/) | Browse monitored employers and their observed listings. |
| [Application tracker](https://openapplybot.pages.dev/jobs/tracker/) | Save opportunities and manage your application progress locally in your browser. |
| [Career tools](https://openapplybot.pages.dev/jobs/tools/) | Use local tools for resume keyword comparison and compensation estimates. |
| [Insights](https://openapplybot.pages.dev/jobs/insights/) | Explore statistics about the collected catalog. |
| [Alerts and feeds](https://openapplybot.pages.dev/jobs/alerts/) | Revisit saved searches, watched companies and RSS feeds. |

## How it works

```mermaid
flowchart TD
    A[Employer career sites and public ATS endpoints] --> B[Python collection adapters]
    B --> C[(Local SQLite catalog)]
    C --> D[Validated public job metadata]
    D --> E[Static site generator]
    E --> F[Cloudflare Pages]
    F --> G[Browser search and job links]
    E --> H[Sitemaps and RSS feeds]
```

The system separates data collection from public delivery:

1. **Collect:** Python adapters retrieve permitted public listing metadata from configured sources.
2. **Validate:** records are normalized and checked before they enter the publishable catalog.
3. **Build:** the static generator creates pages, search data and feeds.
4. **Publish:** the generated site is hosted on Cloudflare Pages.
5. **Discover:** visitors search in their browser and follow the employer's application link.

The public site does not need a production application database or a paid AI API to serve its core discovery experience. AI-agent integrations and richer natural-language job retrieval are an intended extension; they should not be mistaken for a requirement to browse or apply.

## Run locally

### Requirements

- Git
- Python 3.12+
- Python virtual environments
- `flock` on Linux (provided by the `util-linux` package)

Node.js and npm are only needed for browser tests or Wrangler deployment.

### Start a local preview

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
./run-local-preview.sh
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080/).

The preview builds from the snapshot available in your checkout. If that snapshot is old or contains no recent verified listings, the number of visible opportunities may be limited.

### Collect and validate listings

```bash
# Audit selected sources without changing the local database.
./run-scrapers.sh --audit --sources openai,anthropic --workers 2 --retries 0

# Collect listings and rebuild locally.
./run-scrapers.sh --sources openai,anthropic

# Validate the generated site without deploying.
./deploy-cloudflare.sh --check
```

Use `./run-scrapers.sh` for the configured full collection run. Start with a small source selection, review the output and respect each source's terms and rate limits.

### Tests

Install the Python dependencies and run the static-site checks:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r site/requirements.txt
python3 -m unittest discover -s site/tests -v
python3 site/build.py
python3 scripts/seo_audit.py
python3 scripts/deploy_preflight.py
```

Browser tests are documented in [CONTRIBUTING.md](CONTRIBUTING.md).

## Repository structure

| Path | Description |
| --- | --- |
| `site/` | Static website, browser UI, search, build process, tests and brand assets. |
| `backend/` | Employer and ATS collection adapters, plus the optional legacy API. |
| `data/` | Committed public seed data and sanitized reports; active local snapshots are not committed. |
| `scripts/` | Collection, validation, archive, operator and deployment commands. |
| `docs/` | Architecture, source coverage, launch and deployment documentation. |
| `extension/` | Browser extension for launching job searches. |
| `frontend/` | Legacy React development interface. |

## Data quality, privacy and limitations

- Listings are observations, **not a guarantee that a vacancy is still open**. Always verify availability, requirements, compensation and eligibility on the employer's website.
- A missing listing or an empty scraper result does not prove that an employer has no vacancies. Upstream rate limits, timeouts and source changes can affect collection.
- Only collect and publish information that the source permits. Do not bypass authentication, access controls or anti-abuse protections.
- The application tracker stores its data in browser storage. Back up important records and avoid putting sensitive personal information in notes.
- Coverage is limited to configured and monitored sources; it does not represent the entire job market.
- Demo records, where shown, are illustrative and must not be treated as real vacancies.

Read the [privacy notice](https://openapplybot.pages.dev/privacy/), [NOTICE.md](NOTICE.md), [scraper repair log](SCRAPER_REPAIR_LOG.md) and [deployment guide](docs/STATIC_LAUNCH.md) for more detail.

## Contributing

Contributions that improve source reliability, job-link quality, search, accessibility, documentation and tests are welcome.

1. Read [CONTRIBUTING.md](CONTRIBUTING.md).
2. Search existing issues before starting substantial work.
3. Make changes in a focused branch and include test evidence.
4. Never commit credentials, local databases, raw private responses or personal data.

- [Report a bug](https://github.com/OpenApplyBot/jobs/issues/new?template=bug_report.md)
- [Suggest a feature](https://github.com/OpenApplyBot/jobs/issues/new?template=feature_request.md)
- [Report a source or listing correction](https://github.com/OpenApplyBot/jobs/issues/new?template=source_correction.md)
- [Report a security issue](SECURITY.md)

## Deployment

The production site is a static Cloudflare Pages deployment. Collection and publishing are operator-controlled; do not deploy until the generated catalog, official application links and preview have been checked.

See [docs/STATIC_LAUNCH.md](docs/STATIC_LAUNCH.md) for the supported preview, audit, validation and deployment workflow.

## License

The original project software is licensed under [GNU AGPL-3.0-only](LICENSE). Third-party dependencies, employer content and brand assets may have separate terms. See [NOTICE.md](NOTICE.md). OpenApplyBot is not affiliated with the employers whose public listings it indexes.

---

<div align="center">

[Website](https://openapplybot.pages.dev/) · [GitHub](https://github.com/OpenApplyBot/jobs) · [RSS feed](https://openapplybot.pages.dev/feed.xml) · [Press and brand kit](https://openapplybot.pages.dev/press/)

**Discover. Verify. Apply directly.**

</div>
