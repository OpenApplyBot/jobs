# Job discovery workspace redesign

Reference: LinkedIn's public jobs landing page and public help pages on search, filters, saved jobs and alerts. The supplied logged-in results page was not accessible. Adopt interaction patterns, not LinkedIn branding, account scraping or invented data.

## Architecture
- Employer/ATS sources → bounded local subprocesses → SQLite → public allowlisted metadata → content-addressed search shards and independent authorized description shards → static Pages.
- Existing Web Worker handles keyword matching/ranking; UI filters use multi-select, independent discovery/verified posting dates, saved and viewed state. Desktop detail pane and mobile dialog share the same data. Description shards load only on selection and are bounded to 100 jobs per file.
- Explicit ATS workplaceType and Lever numeric salary ranges, expanded skill taxonomy, source-specific date semantics. Greenhouse updated_at is not first publication; Lever createdAt and Ashby last published are retained separately, not promoted into original posting dates. Existing unverified date fields are hidden from display until reliable evidence is supplied.
- Authorized description mappings for Schema.org JobPosting, Greenhouse, Lever and Ashby. Use data/source-permissions.json only after documenting redistribution rights. A description can be displayed without eligible Google JobPosting markup; strict schema validation remains separate. No automatic authorization.
- Fix Wrangler debug flag using WRANGLER_LOG=debug.

## Operator
Run python3 site/build.py for preview, bash scripts/publish-static.sh --sources <authorized-slugs> for a real scrape, and bash scripts/deploy-pages.sh --check for validation. No LinkedIn data collection. Source-by-source live health testing and authorization are still required; no fake salary, applicant count, recruiter relationship, Easy Apply or AI match score. Remaining scope includes full worker-based faceting, salary/experience range UI, source-specific adapters beyond these three, complete mobile tracker redesign, accessibility audits and actual production performance measurement.
