# OpenApplyBot

**Find your next opportunity.**

Independent job discovery from official company careers pages. Local scraping, static public delivery, no user account required.

**Website:** https://openapplybot.pages.dev (reserved Direct Upload project; deploy using Wrangler).

## Architecture

Ubuntu Python scrapers → local SQLite → public metadata snapshot + append-only sanitized reports → GitHub → Cloudflare Pages static website. Browser-side filtering and saved jobs. No production database, API, queue, or paid service is required. The existing Docker-based stack remains available for internal development.

## Start

```bash
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
bash scripts/publish-static.sh --sources openai,anthropic
python3 -m http.server 8080 --directory site/dist
```

Review source permissions and output before publishing. To publish from a clean, authenticated main checkout: `bash scripts/publish-static.sh --push --deploy`. See [launch instructions](docs/STATIC_LAUNCH.md) and [registered sources](docs/DOMAINS_COVERED.md). The source manifest reflects historic validation, not a guarantee of current availability. No demo jobs, raw scrape payloads, credentials or personal data should be committed.

No license file is currently defined; all rights remain with the copyright holder unless the maintainers add a license.

Explore [the demo](https://openapplybot.pages.dev/demo/) or see [growth and indexing instructions](docs/GROWTH.md). Demo records are fictional and never exported as jobs.

## Search and syndication
- [Sitemap index](https://openapplybot.pages.dev/sitemap.xml) · [RSS](https://openapplybot.pages.dev/feed.xml) · [Job directory](https://openapplybot.pages.dev/job-directory/)
- [LLM overview](https://openapplybot.pages.dev/llms.txt) · [Public collections](https://openapplybot.pages.dev/explore/) · [Hiring insights](https://openapplybot.pages.dev/insights/)
- [SEO and launch playbook](docs/SEO_LAUNCH.md). Run `python3 scripts/seo_audit.py` after building. IndexNow is opt-in after deployment.

[Growth operator setup](docs/GROWTH_SETUP.md) · [Student resources](https://openapplybot.pages.dev/students/) · [RSS alerts](https://openapplybot.pages.dev/alerts/)

## Brand and press
[Public press kit](https://openapplybot.pages.dev/press/) · [Brand integration](docs/BRAND_SETUP.md). The supplied v1.0 identity uses violet and theme-aware assets. The full original archive must be imported once with `python3 scripts/import-brand-kit.py /path/to/kit.zip`, then committed; no font files or external services required.
