# OpenApplyBot public release

Run `python3 site/build_release.py` from the repository root. Deploy the resulting `site/dist` with Cloudflare Pages advanced mode. Use `npx wrangler pages dev site/dist` for local routing.

This release preserves the public data from Pages deployment 21909221 on 26 December 2026. The homepage is site/home.html. Other static routes, icons, search shards, lookups and sitemaps are in site/production. The job detail handler in site/detail-worker.mjs was reconstructed from public responses. The original unpublished generator and function source were unavailable.

The build works offline and validates the catalog before writing output. To refresh, update the snapshot, directory pages, lookup tables, job links and sitemaps together. Review the expected count in build_release.py and preview the result before promoting it. Do not use the legacy catalog generator for this snapshot.

## Deployment checks

Before publishing, confirm that the Pages build log reports 87,555 validated job IDs, 177 shards and 646 companies. After publishing, check the homepage, search, setup and a job detail URL against the production domain. Confirm that the active deployment references the intended Git commit.
