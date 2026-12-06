# OpenApplyBot Jobs

Independent job discovery from official company careers pages. Local scraping, static public delivery, no user account required.

**Target website:** https://openapplybot.pages.dev (not reserved until a Cloudflare Pages project is created).

## Architecture

Ubuntu Python scrapers → local SQLite → public metadata snapshot + append-only sanitized reports → GitHub → Cloudflare Pages static website. Browser-side filtering and saved jobs. No production database, API, queue, or paid service is required. The existing Docker-based stack remains available for internal development.

## Start

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
bash scripts/publish-static.sh --sources openai,anthropic
python3 -m http.server 8080 --directory site/dist
```

Review source permissions and output before publishing. To publish from a clean, authenticated main checkout: `bash scripts/publish-static.sh --push`. See [launch instructions](docs/STATIC_LAUNCH.md) and [registered sources](docs/DOMAINS_COVERED.md). The source manifest reflects historic validation, not a guarantee of current availability. No demo jobs, raw scrape payloads, credentials or personal data should be committed.

No license file is currently defined; all rights remain with the copyright holder unless the maintainers add a license.
