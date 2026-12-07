# Release and launch checklist

Use this checklist for a public launch. Mark checks only after verifying the actual result.

## GitHub

- [ ] Verify repository About description, website and topics.
- [ ] Upload `site/assets/brand/github-social-preview.png` in Settings → General → Social preview.
- [ ] Verify README links, license, notices, issue templates and private vulnerability reporting.
- [ ] Confirm latest main CI status and resolve or document known launch-blocking defects.
- [ ] Verify the exact deployed version is available as Corresponding Source.
- [ ] Pin the repository on the organization profile if desired.

## Production

- [ ] Refresh the active catalog from approved sources; inspect counts, freshness, rate limits and failed sources.
- [ ] Validate the build and preview with the [operator guide](STATIC_LAUNCH.md).
- [ ] Verify the deployed website on desktop and mobile, especially search, filters, tracker and demo.
- [ ] Confirm press resources, contact links, privacy page, sitemap and RSS are reachable.
- [ ] Check social link previews before posting.
- [ ] Avoid an automatic Git-only deployment overwriting the locally refreshed catalog.

## Distribution

- [ ] Publish accurate launch announcement on Product Hunt, relevant communities and social channels.
- [ ] Use the [public press kit](https://openapplybot.pages.dev/press/) for brand artwork.
- [ ] Provide a clear website link, repository link and feedback channel.
- [ ] Label promotional art as artwork, not screenshots.
- [ ] Follow community posting rules; avoid fake reviews, manufactured votes or spam.

## After launch

- [ ] Monitor real feedback, broken job links, site errors and hosting limits.
- [ ] Prioritize data reliability and accessibility fixes.
- [ ] Check Search Console indexing and analytics without claiming results prematurely.
- [ ] Tag a release only after confirming production and its matching source revision.

Related: [SEO launch](SEO_LAUNCH.md), [growth setup](GROWTH_SETUP.md), [brand setup](BRAND_SETUP.md), [scraper repair log](../SCRAPER_REPAIR_LOG.md).
