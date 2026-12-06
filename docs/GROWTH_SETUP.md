# Growth execution — operator setup

## Local and production
Run from ~/code/jobs. Install Pillow for PNG cards, keep local preview separate from deployment:
```bash
git pull --ff-only origin main
source .venv/bin/activate
pip install -r site/requirements.txt
python3 site/build.py
python3 scripts/seo_audit.py
python3 -m http.server 8080 --directory site/dist
```
Deploy only after preview: `npx --yes wrangler@4.171.0 pages deploy site/dist --project-name openapplybot --branch main`. Do not rebuild between deployment and IndexNow verification. Keep your existing local snapshot and review dirty files with git status.

## IndexNow 403
After deploying the new build: `python3 scripts/indexnow.py --check`. Confirm the key URL printed returns HTTP 200 and the exact plain-text key without redirects. Add the canonical URL-prefix site in Bing Webmaster Tools (import verified Google Search Console property if available); submit sitemap.xml. Test only one URL: `python3 scripts/indexnow.py --apply --url https://openapplybot.pages.dev/`. If the generic endpoint gives 403, inspect the response body and confirm key reachability in Bing; optionally test the documented Bing endpoint explicitly with `--endpoint bing` once. Do not keep repeating failed submissions. Only batch when a single URL succeeds. 202 means received, verification may be pending, not indexed.

## Google Jobs
Read https://developers.google.com/search/docs/appearance/structured-data/job-posting. `data/source-permissions.json` starts empty. For a source with documented redistribution permission, add its manifest slug with `redistribution_allowed: true` and `permission_reference` describing the permission (public reference only). The scraper automatically enriches only matching raw JobPosting objects with explicit genuine datePosted, description and postal address. Other source formats need adapter-specific mapping/review; the allowlist alone does not make them eligible. Manual authorized metadata may still be added to data/verified-job-details.json. Verify completeness, rights, eligibility claims and expiration before publication. No fabricated data. See `site/authorized_enrichment.py` for accepted fields.
Create a Google Cloud project, enable Indexing API, create service account, download its JSON credentials only if your organization permits, add that service account email as owner of the verified URL-prefix property in Search Console. Keep credentials outside Git, chmod 600. Install google-auth and requests, export GOOGLE_APPLICATION_CREDENTIALS, and use scripts/google_indexing.py in dry-run mode before --apply. Google approval/quota and actual indexing are external.

## Analytics and AdSense
Cloudflare Web Analytics manual installation: copy the public beacon token (not API token). Export OPENAPPLY_ANALYTICS_TOKEN before building; only opted-in visitors on public production pages send analytics. Do not enable simultaneous automatic beacon injection if using this consent gate. In Google AdSense, add site, verify ownership and ads.txt, request review, enable Auto ads, configure Google-certified consent messages in Privacy & messaging. Never click your own ads. Review privacy and CSP on live pages.

## Ubuntu scheduler
Default install: `bash scripts/install-timer.sh` runs local scrape at 20:00 system time, no push/deploy. Inspect `systemctl --user list-timers` and `journalctl --user -u openapplybot.service -n 100 --no-pager`. Run manually with `systemctl --user start openapplybot.service`. Once ready, commit/stash reviewed changes, confirm Git SSH and Wrangler OAuth work noninteractively, then run `bash scripts/install-timer.sh --publish` for daily scrape, validation, push and deploy. Local preview edits must be clean before publishing. If laptop is off, the persistent timer catches up when user manager runs; no guaranteed scraping during sleep. Disable with `systemctl --user disable --now openapplybot.timer`.

## Telegram
Create a channel and bot via @BotFather, add bot as admin with posting permission only. Keep token private, never commit it. Set OPENAPPLY_TELEGRAM_TOKEN and OPENAPPLY_TELEGRAM_CHANNEL (public @channel or numeric chat ID). Run `python3 scripts/telegram_digest.py` to preview and `python3 scripts/telegram_digest.py --apply` to send once. Exact repeated digest is skipped. Only send to a channel you administer with opt-in subscribers. Manual send after validating the data; timer does not send automatically.

## Distribution
Share /students/, /internships/latest/, /jobs/freshers/latest/, /alerts/ and company RSS with permitted college/community channels. The student page includes a link embed snippet; not an affiliation claim. Send weekly original reports using monitored-source counts, explain sampling and gaps. Use docs/SEO_LAUNCH.md for Product Hunt, Show HN, AlternativeTo, LinkedIn, X and Reddit listing/outreach. These are manual external actions.

## Browser extension
Open brave://extensions, enable Developer mode, choose Load unpacked, select ~/code/jobs/extension. This minimal search launcher requests no special permissions. Store publication, richer browser integration and review are not completed.

## Limits
Progressive search loads all shards eventually; no dedicated worker or server index. Social PNGs are limited to 750 newest jobs plus eligible core/collection pages, up to 1,200 cards, to preserve the 19k local file budget; the rest use a shared card. Location normalization is limited to selected aliases. Job IDs remain stable opaque URLs. Unverified jobs are retained locally for 30 days and excluded from active SEO; only confirmed deadlines are treated as closed, not scraper failures. No email/push alert backend, no claimed backlinks or real traffic growth, no paid services.
