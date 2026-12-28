# Company metadata registry

The scraper manifest remains the source of truth for company identity, company slug,
official career URL and official domain. This file stores only reviewed overrides
that cannot be inferred safely from the manifest.

## Update behavior

Every successful `python3 site/build.py` reads this registry and regenerates
`site/dist/data/companies.json`. New jobs automatically appear under the matching
company profile and inherit the company's official website, logo/fallback and
reviewed LinkedIn links. Existing overrides remain stable across catalog refreshes.

## Schema

`data/company-metadata.json`:

```json
{
  "schema_version": 1,
  "companies": {
    "company-slug-from-manifest": {
      "website": "https://www.example.com/",
      "linkedin_company": "https://www.linkedin.com/company/example/",
      "last_verified": "2026-12-28",
      "people": [
        {
          "name": "Public profile name",
          "role": "Engineering Recruiter",
          "linkedin_url": "https://www.linkedin.com/in/public-profile/",
          "evidence_url": "https://www.example.com/team/",
          "verified_at": "2026-12-28",
          "contact_permission": true
        }
      ]
    }
  }
}
```

Only HTTPS links are accepted. LinkedIn company URLs must use linkedin.com.
People are published only when the URL is a LinkedIn /in/ profile, an HTTPS
evidence URL and a verification date are supplied, and `contact_permission`
is explicitly true. Do not add guessed identities, private contact details,
scraped LinkedIn data, or profiles without permission to surface them.

An empty registry is intentional until company pages and professional profiles
have been checked. Company websites default to the HTTPS domain already present
in the scraper manifest. Logos use the existing locally hosted company icon
assets where available. Missing metadata is shown as missing, never fabricated.
