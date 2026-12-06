# Growth and indexing
Production: https://openapplybot.pages.dev. Direct Upload (not Git integration). Run `bash scripts/publish-static.sh --push --deploy` on Ubuntu after Wrangler authentication. Demo uses five fictional records, no apply links, noindex, separate browser state, excluded from real snapshot, feeds and sitemap; auto-shown when no fresh listings exist.

## Organic growth
- Submit https://openapplybot.pages.dev/sitemap.xml after verifying URL-prefix ownership in Search Console; inspect representative real pages. Noindex demo and thin hubs. Add source-approved descriptions, exact datePosted and structured location before enabling JobPosting and Indexing API; never send sample URLs. See https://developers.google.com/search/docs/appearance/structured-data/job-posting.
- Share real role and location hubs with placement cells, relevant Telegram and Discord groups, and relevant subreddits only with permission. No unsolicited bulk posts. Use RSS for opt-in syndication. Publish weekly original monitored-source analytics, link to methodology, avoid interpreting disappearance as closure.
- Create curated GitHub lists after real data exists, not empty repos. Use exact employer links, timestamps and a link to the matching site hub. Public dataset index and feed available now. External account setup, posting, outreach and publisher approval are manual.
- AdSense Auto ads code is enabled on eligible production pages; actual ad serving requires account approval and applicable consent.
- Track Search Console clicks, impressions, indexed real pages, and returning usage with consent-aware analytics. No fake traffic or ranking guarantees.

## Data scope
First observed time preserved across refreshes while record remains stored; existing snapshots without first_seen remain unknown until migration. Skills/levels based on explicit title/department terms, not verified eligibility. Salary only if source supplies compensation. No invented graduation batch, immigration, degree or deadlines. Current analytics reflect one recent snapshot; long-term lifecycle and salary history need historical ingestion. Resume tool is deterministic keyword overlap; salary converter is gross, not tax advice.

## Google Jobs: guarded implementation
`data/verified-job-details.json` maps actual job IDs to manually verified, redistribution-authorized data: redistribution_allowed=true, source_url matching job.url, datePosted matching original posting date, full plain-text description, address with two-letter addressCountry and addressLocality, optional addressRegion and validThrough ISO timestamp with timezone. Do not fill with dummy or inferred information. The builder only emits JobPosting for qualifying real detail pages, shows the same description on-page, and outputs data/indexing-eligible.json. Expired metadata is rejected. Site owner must verify actual availability, review markup using Rich Results Test, and remove expired vacancies promptly.

After deploying, verify URL-prefix property, enable Indexing API and add authorized service account in Search Console. Keep credentials OUTSIDE repository. Install google-auth and requests into local venv, set GOOGLE_APPLICATION_CREDENTIALS to your private service-account JSON, then run:
```bash
.venv/bin/pip install google-auth requests
.venv/bin/python scripts/google_indexing.py
.venv/bin/python scripts/google_indexing.py --apply --limit 100
```
Dry-run first. Actual notifications check live markup and deduplicate previously sent fingerprints; deleted notifications require HTTP 404/410. Monitor stale or changed live pages manually. No credential, verification, quota grant, indexing submission, or ranking is claimed here.

## UI and advertising update
AdSense verification publisher ca-pub-1363188339661193 and ads.txt are included. Live Auto ads script is loaded only on eligible public pages (individual job pages require complete authorized descriptions) on https://openapplybot.pages.dev; private tracker, demo, and local preview do not request ads. Enable Auto ads for this site and configure Google-certified consent messaging in AdSense before monetizing regulated regions. Approval and actual impressions are Google-controlled. Favicons use Google's public favicon service with initials fallback (third-party requests). Tracker data is device-local, including notes and follow-up dates. Internship classification is shared across build, ingestion and collection exports. Old /radar/ redirects to discover.

See [SEO launch playbook](SEO_LAUNCH.md) for sitemap submission, IndexNow, Markdown discovery, off-page outreach and reporting. No external submissions are performed by the build.
