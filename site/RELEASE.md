# OpenApplyBot public release

Run `python3 site/build_release.py` from the repository root. Deploy the resulting `site/dist` with Cloudflare Pages advanced mode. Use `npx wrangler pages dev site/dist` for local routing.

This release preserves the public data from Pages deployment 21909221 on 26 December 2026. The homepage is site/home.html. Shared navigation, creator attribution and the HUMAN / MACHINE switch are injected from site/footer.html. Identity metadata and structured data are injected from site/identity/head.html. Other static routes, icons, search shards, lookups and sitemaps are in site/production. The build validates the XML image sitemap and publishes the project About page plus llms.txt and llms-full.txt. The job detail handler in site/detail-worker.mjs was reconstructed from public responses. The original unpublished generator and function source were unavailable.

The build works offline and validates the catalog before writing output. To refresh, update the snapshot, directory pages, lookup tables, job links and sitemaps together. Review the expected count in build_release.py and preview the result before promoting it. Do not use the legacy catalog generator for this snapshot.

## Company directory

The Pages build reads `data/employers.csv` (5,944 existing public company and source labels), the scraper manifest, the pinned jobs plus direct boards, and `data/companies.csv.gz`. This produces 118,485 profile URLs for this release. Counts refer to directory profiles. Names may include distinct brands, regional operations or legacy board names. The build joins listings by employer and keeps the original 668 slugs. Historical listings never enter the job index.

The supplement is a snapshot of [BigPicture Q4 2023](https://huggingface.co/datasets/bigpictureio/companies-2023-q4-sm) under [ODC-By 1.0](https://opendatacommons.org/licenses/by/1-0/). To regenerate, download the source CSV gzip and run `python3 scripts/select_companies.py /path/to/companies-2023-q4-sm.csv.gz` with Python 3.11 or newer. The selector prioritizes known brands and employer matches, then organizations reporting 1,000+ employees with a website, industry, country and city. This is a coverage criterion, not a global business ranking. Review changed handles, websites and company data before updating the snapshot.

Use `data/company-highlights.json` for curated summaries, specialties, office directories and careers links. Store reviewed website and LinkedIn corrections in `data/company-metadata.json` keyed by the public slug. The company worker reads a bucket from `/directory/` and up to 40 jobs per request. The People tab opens LinkedIn searches or company people pages. Static preview servers without the Pages worker cannot render the dynamic profiles.

## Deployment checks

The release build includes 91,948 job IDs, 199 shards and 668 employer names with jobs. Check the company directory, a job detail link, one active employer and one company without jobs in the Pages preview before promoting a release.

## Supplemental company facts

The directory stores company facts at build time. It does not require a LinkedIn session. The footer links to the data credits in About. The CSV in `data/employer-matches.csv` maps historical labels to BigPicture records by employer and domain. Rows without prior domains use matching employer names plus hiring host or brand and website signals. Keep unmatched companies searchable. Never manufacture LinkedIn URLs from company slugs.

To refresh the supplemental Wikidata file, export these queries as SPARQL XML. Fetch headquarters and founding dates in small batches using the Q identifiers matched in the first pass. Run `python3 scripts/import_public_profiles.py site/dist/directory organizations.xml` first, then repeat with the combined details XML as the third argument and rebuild. Review the matched records before publication.

```sparql
SELECT ?item ?id ?website ?label ?description WHERE {
  ?item wdt:P4264 ?id; wdt:P856 ?website; rdfs:label ?label.
  FILTER(LANG(?label)="en")
  OPTIONAL { ?item schema:description ?description. FILTER(LANG(?description)="en") }
}
```

```sparql
SELECT ?item ?year ?hqLabel WHERE {
  VALUES ?item { wd:Q95 }
  OPTIONAL { ?item wdt:P571 ?date. BIND(YEAR(?date) AS ?year) }
  OPTIONAL { ?item wdt:P159 ?hq. ?hq rdfs:label ?hqLabel. FILTER(LANG(?hqLabel)="en") }
}
```
