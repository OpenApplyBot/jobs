# Local operator and Cloudflare Pages deployment

The public website is static. The operator's laptop runs collection and holds the active SQLite database; neither SQLite nor the large active catalog is committed to Git.

## Requirements and preview

On Linux install Git, Python 3.12+, python3-venv and util-linux (flock). Authenticate Git with your own credentials. Node.js/npm is required only for browser tests and Wrangler deployment.

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
./run-local-preview.sh
```

The root operator scripts require a main checkout and fast-forward from origin. They create a virtual environment and install dependencies as needed. Open http://127.0.0.1:8080/.

## Collect, audit, publish

```bash
# Audit sources without changing the database.
./run-scrapers.sh --audit --failed-only --workers 2 --retries 0

# Refresh the local catalog and build.
./run-scrapers.sh

# Check the build, without uploading.
./deploy-cloudflare.sh --check

# Deploy only after reviewing data and preview.
./deploy-cloudflare.sh
```

For a focused audit use `--sources northrop_grumman,ptc`. Audit checkpoints live under `~/.local/share/openapplybot/audit/`; Ctrl+C preserves completed results. `--skip-rate-limited` skips sources whose most recent recorded result was HTTP 429. Respect rate limits and source access restrictions.

The operator logs are in `~/.local/share/openapplybot/logs/`. SQLite is in `~/.local/share/openapplybot/jobs.sqlite3`. Active snapshots are in `data/active/` (ignored by Git); the committed `data/jobs.json` is a fallback seed. Treat generated builds, databases, raw responses and credentials as local data.

Capacity checks default to 1,000,000 records or 2,000,000,000 bytes. A rollover writes public metadata to dated JSONL parts under `data/history/`, verifies the Git push and retains the previous database before installing a fresh one. These are operational thresholds, not proof that every dataset at that scale can be hosted. Git capacity is finite. Do not manually delete databases to recover from a network or deployment failure.

## Cloudflare Pages: Direct Upload

The original production project uses Direct Upload. Use the validated operator deployment above with your own authorized Wrangler account. The deployment script targets project `openapplybot`, branch `main`; verify your account and intended project before deploying.

For a cache-related upload error, inspect the private logs, check Cloudflare status and try `./deploy-cloudflare.sh --skip-caching` once if appropriate. Do not share unredacted logs. A failed deployment is not a reason to clear the database.

## Cloudflare Pages: Git integration

A separately created Git-connected Pages project can build the repository directly. Configure:

| Setting | Value |
| --- | --- |
| Repository | OpenApplyBot/jobs |
| Production branch | main |
| Framework preset | None |
| Root | repository root |
| Output | site/dist |
| Python version | 3.12 (use a supported build-image version) |

Build command:

```bash
python3 -m pip install -r site/requirements.txt && OPENAPPLY_SOCIAL_MODE=shared python3 site/build.py && python3 scripts/deploy_preflight.py && python3 scripts/seo_audit.py
```

No production database or paid API credentials are needed. Disable unnecessary preview builds. Git builds can only access the committed seed, **not** the operator's current ignored `data/active/` snapshot. Automatic code deployment may replace a newer catalog with an older seed; do not enable automatic production builds until a deliberate data-publication strategy is in place. Cloudflare does not convert existing Direct Upload projects to Git integration. Do not delete the live project to reuse its name.

## Launch validation

- Inspect a recent collection report and verify representative official job links.
- Preview mobile and desktop, search, filters, tracker backup/restore and demo.
- Run static build, asset preflight, SEO and browser checks.
- Check production home, jobs, internships, tracker, press, privacy, sitemap and RSS.
- Confirm actual deployment and data freshness before announcing availability.
- Verify publisher identity, source permissions and privacy disclosures. Do not claim ad approval, indexing, traffic or complete coverage without evidence.

## Cache behavior

HTML and stable data aliases revalidate; content-fingerprinted assets and data shards are immutable. Existing tabs may need a reload after a new snapshot. Browser storage keys remain stable. Verify response headers after publishing.

See [repository launch checklist](REPOSITORY_LAUNCH.md), [SEO launch guide](SEO_LAUNCH.md) and [brand setup](BRAND_SETUP.md).
