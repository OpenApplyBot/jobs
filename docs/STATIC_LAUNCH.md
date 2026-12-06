# OpenApplyBot static launch

## One-time Ubuntu setup

Install Python 3, python3-venv, git and util-linux (flock). Clone using your own authenticated Git credentials; no tokens in this repo.

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
bash scripts/publish-static.sh --sources openai,anthropic
python3 -m http.server 8080 --directory site/dist
```

After reviewing source permission, data and preview, merge the launch branch and use a fresh clean main checkout (the preview scrape changes data/jobs.json, data/reports/ and data/collections/). Publish:

```bash
bash scripts/publish-static.sh --push
```

Run manually every 6 hours initially, or use your own user-level systemd timer with an absolute working directory and authenticated Git SSH remote. The script prevents overlapping runs, checks for a clean main checkout, fast-forwards from origin, scrapes locally, builds, commits ONLY data/jobs.json and data/reports/, then pushes. Never force-push. A failed push leaves the local commit available for manual retry. SQLite is in ~/.local/share/openapplybot/jobs.sqlite3. Each UTC day's report is appended to data/reports/YYYY-MM-DD.jsonl; no raw responses or exception logs. Reports record counts, timeout/error/empty status and publish timestamp. Monitor Git repository size; archive old reports outside the production branch if needed.

Review each source's terms and robots directives before collection/publication. The projection accepts only official domain suffixes and a conservative list of common ATS domains; review omissions instead of widening it indiscriminately. Select approved sources with --sources slug1,slug2; default is the registered manifest. Empty or failed scrapes do not prove closure; the scraper retains recent observations for at most 72 hours. Public links must be HTTPS and credential-free. Existing adapters remain unchanged. Check links and source quality before launch.

## Deploy to reserved Cloudflare Pages project

The user reserved openapplybot.pages.dev via Wrangler Direct Upload. No native Git integration. For manual UI-only deployment:

```bash
python3 site/build.py
bash scripts/deploy-pages.sh
```

For end-to-end publication with authenticated Git and Wrangler:

```bash
bash scripts/publish-static.sh --push --deploy
```

Reports and curated GitHub Markdown collections are committed; deployment occurs only after successful build and push. A failed deploy can be retried without scraping.

## Launch checks

- Run a small live scrape first, inspect the report and verify representative official links.
- Run the build, preview mobile and desktop, test keyboard navigation, saved state and filters.
- Check live deployment, sitemap, metadata and indexing; verify Search Console.
- Publish a real contact channel, confirm publisher identity and source rights, review privacy policy.
- The user-provided AdSense publisher and ads.txt are configured. Enable Auto ads in the account, request site review, configure certified consent messaging, and test actual ad serving/CSP on the deployed site. No ads in demo or tracker.
- Add Google JobPosting only with eligible complete and accurate employer data and removal lifecycle.
- Monitor stale listings, asset limits and repository growth. Existing Docker setup remains for internal legacy use.

## Cache-safe deployments
HTML and stable metadata/data aliases revalidate on each request. Built HTML references SHA-256 content-fingerprinted assets and pins one versioned data manifest; each shard also has its own fingerprint. Immutable paths cache for one year. Legacy public aliases remain available with revalidation for older clients. Existing localStorage keys are unchanged. A tab kept open across a deployment may need to reload if a previous snapshot is no longer available; search shows a reload action instead of mixing shards. Old cached HTML may require one hard reload during migration. Cloudflare `_headers` uses explicit detach/re-attach rules to avoid conflicting cache directives. Check production response headers after deployment.

## Upload troubleshooting
Run `bash scripts/deploy-pages.sh --check` to inspect file sizes, count and SEO integrity without uploading. Run `bash scripts/deploy-pages.sh --skip-caching --debug` once for differential upload errors. This does not change HTTP/browser caching. Logs are local and private; redact tokens and authorization headers before sharing. If failure persists, check Cloudflare status and the upload error HTTP code. Optional `bash scripts/deploy-pages.sh --shared-social --skip-caching --debug` rebuilds using one shared PNG instead of per-page cards, preserving job pages, data and sitemap. Normal builds retain per-page social cards. Avoid rebuilding after deployment before IndexNow verification. No new service, account or paid plan needed.
