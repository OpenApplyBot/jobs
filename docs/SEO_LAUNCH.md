# SEO and distribution launch playbook

## Build and verify

```bash
python3 site/build.py
python3 scripts/seo_audit.py
python3 scripts/indexnow.py
```

Sitemap index separates real canonical pages, companies, collections and jobs (5,000 URLs maximum per child). Job lastmod is the date of the visible observation, never an invented posting date. Other lastmod values are omitted. The HTML directory links all generated individual job pages (up to 14,000). Demo and tracker are noindex, not blocked from crawling. Markdown copies are noindex to avoid duplicate search results. llms.txt and llms-full.txt are optional discovery resources, not ranking signals. See https://llmstxt.org/ and https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap.

## After deployment

- Verify homepage, robots.txt, sitemap.xml, child sitemaps, ads.txt and llms.txt return HTTP 200. Verify expired job URLs return 404. Use Search Console live inspection.
- Google: https://search.google.com/search-console — verify URL-prefix property, submit sitemap.xml, inspect home, internships, companies and representative eligible jobs. Monitor Pages and Search results. Google's Indexing API is restricted to eligible JobPosting pages; do not submit generic pages using it.
- Bing: https://www.bing.com/webmasters/ — import verified Search Console site or verify separately and submit sitemap.xml.
- IndexNow: run `python3 scripts/indexnow.py --apply --limit 1000` after deploying. Checks live manifest and public key, submits changed/new/confirmed removed URLs, tracks fingerprints locally. Repeat in reasonable batches and respect HTTP 429. Google indexing is separate. https://www.indexnow.org/documentation
- Indexing and ranking are not guaranteed.

## Off-page SEO and legitimate referral acquisition

| Channel | Destination / action | Priority | Status |
|---|---|---|---|
| GitHub | https://github.com/OpenApplyBot/jobs — homepage, description, topics, real job collections | P0 | README prepared |
| Google Search | https://search.google.com/search-console | P0 | Owner verification/submission |
| Bing | https://www.bing.com/webmasters/ | P0 | Owner setup |
| Product Hunt | https://www.producthunt.com/ — launch with real screenshots, no incentivized votes | P1 | Not submitted |
| Hacker News | https://news.ycombinator.com/show — Show HN when usable | P1 | Not submitted |
| AlternativeTo | https://alternativeto.net/ — suggest relevant alternative if accepted | P2 | Not submitted |
| LinkedIn | https://www.linkedin.com/ — original weekly hiring analysis | P1 | Not posted |
| Reddit | https://www.reddit.com/ — relevant communities permitting promotion | P1 | Not posted |
| Telegram / WhatsApp / Discord | Opt-in job communities, useful real collections | P1 | Not posted |
| College career cells | Ask placement officers to share internship resource | P0 | Outreach pending |
| Career newsletters and bloggers | Pitch methodology and original aggregate insights | P1 | Outreach pending |

No directory spam, paid link farms, fake reviews, link exchanges or bulk unsolicited messages. Disclose sponsorship and qualify sponsored links. Publishers independently decide whether to list or link. https://developers.google.com/search/docs/essentials/spam-policies

## Listing copy

Name: OpenApplyBot
URL: https://openapplybot.pages.dev/
Tagline: Discover jobs directly from employer career sites.
Description: OpenApplyBot helps job seekers explore recently observed company vacancies, filter internships and roles, and manage applications privately in their browser. Browse company listings, job collections and hiring snapshot insights without creating an account. Always verify the role on the employer's own site.
Contact: openapplybot@gmail.com
Assets: /assets/logo.svg and /assets/social.svg (SVG; supply PNG screenshots where required).

## Outreach template

Subject: Free employer-direct internship resource for your students

Hello, OpenApplyBot aggregates recently observed public employer career listings and provides free search, internship filters and a browser-local application tracker. If useful to your students, please review https://openapplybot.pages.dev/internships/ and share it through your official resources. Each listing links to the employer; students should confirm availability and eligibility there. Feedback is welcome at openapplybot@gmail.com.

## Weekly metrics

Record indexed URLs, impressions, clicks, CTR, top queries, referral visits, stale listing reports, source coverage and earned links. Publish original monitored-source trends, not unsupported market claims. Track apply clicks only with consent-aware analytics. Do not submit empty collections or fictional jobs.

### Troubleshooting IndexNow verification
If fetching the site's manifest returns HTTP 403, the production preflight failed before any URL submission. The utility identifies itself with an explicit OpenApplyBot user agent and requests revalidation. Check the manifest URL with curl and inspect the returned Cloudflare ray ID/security events if blocked. Do not bypass ownership verification or disable security globally. The script must confirm both the live manifest and key file. HTTP 429 from IndexNow itself is a separate error; respect Retry-After.

See [Growth execution operator setup](GROWTH_SETUP.md) for IndexNow key diagnostics, approved source enrichment, local scheduling, Telegram and analytics setup.
