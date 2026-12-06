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

After reviewing source permission, data and preview, merge the launch branch and use a fresh clean main checkout (the preview scrape changes data/jobs.json and data/reports/). Publish:

```bash
bash scripts/publish-static.sh --push
```

Run manually every 6 hours initially, or use your own user-level systemd timer with an absolute working directory and authenticated Git SSH remote. The script prevents overlapping runs, checks for a clean main checkout, fast-forwards from origin, scrapes locally, builds, commits ONLY data/jobs.json and data/reports/, then pushes. Never force-push. A failed push leaves the local commit available for manual retry. SQLite is in ~/.local/share/openapplybot/jobs.sqlite3. Each UTC day's report is appended to data/reports/YYYY-MM-DD.jsonl; no raw responses or exception logs. Reports record counts, timeout/error/empty status and publish timestamp. Monitor Git repository size; archive old reports outside the production branch if needed.

Review each source's terms and robots directives before collection/publication. The projection accepts only official domain suffixes and a conservative list of common ATS domains; review omissions instead of widening it indiscriminately. Select approved sources with --sources slug1,slug2; default is the registered manifest. Empty or failed scrapes do not prove closure; the scraper retains recent observations for at most 72 hours. Public links must be HTTPS and credential-free. Existing adapters remain unchanged. Check links and source quality before launch.

## Reserve Cloudflare Pages domain

In Cloudflare Dashboard > Workers & Pages > Create > Pages > Connect to Git, select OpenApplyBot/jobs, project name openapplybot, production branch main, root directory repository root, framework preset None, build command python3 site/build.py, output directory site/dist. Use the free plan. Cloudflare assigns openapplybot.pages.dev only if that project name is available; this repo cannot reserve it. If Cloudflare assigns a different name, set SITE_ORIGIN to the actual HTTPS origin in the Pages build environment before publishing. Enable automatic production builds only, and disable preview builds if not needed. This consumes one build per pushed data snapshot; 4/day is about 120/month. No Workers, D1, R2 or paid APIs required.

## Launch checks

- Run a small live scrape first, inspect the report and verify representative official links.
- Run the build, preview mobile and desktop, test keyboard navigation, saved state and filters.
- Check live deployment, sitemap, metadata and indexing; verify Search Console.
- Publish a real contact channel, confirm publisher identity and source rights, review privacy policy.
- Enable ads only after approval, configure consent for applicable regions, revise CSP/privacy and publish the network-provided ads.txt. Never invent publisher IDs or load ads in empty views.
- Add Google JobPosting only with eligible complete and accurate employer data and removal lifecycle.
- Monitor stale listings, asset limits and repository growth. Existing Docker setup remains for internal legacy use.
