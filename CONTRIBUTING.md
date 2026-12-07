# Contributing to OpenApplyBot

Thanks for helping make employer-direct job discovery more useful. Contributions to search, accessibility, data accuracy, scraping adapters and documentation are welcome.

## Before starting

- Search existing issues and discuss substantial changes before implementing them.
- Work in a focused branch. Keep changes small and explain the problem, approach and test results.
- By submitting a contribution, you agree to license your original contribution under AGPL-3.0-only, and confirm you have the right to submit it. Preserve third-party notices; do not submit code or assets you cannot license or redistribute.

## Scraper requirements

- Use official employer career pages or authorized public ATS endpoints. Review source terms and applicable permissions.
- Keep company-specific modules in `backend/app/scrapers/`; reuse shared adapters.
- Use bounded timeouts, conservative request rates and pagination safeguards. Respect access controls; do not circumvent authentication or blocking.
- Return accurate titles, stable identifiers and official HTTPS application links. Never fabricate listings, salaries, eligibility or posting dates.
- Do not publish raw payloads, credentials, personal information or unauthorized descriptions.
- Validate empty results separately from errors; register sources only after local checks. Update source coverage documentation.

## Verify locally

```bash
git clone https://github.com/OpenApplyBot/jobs.git
cd jobs
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt -r site/requirements.txt
python3 -m unittest discover -s site/tests -v
python3 site/build.py
python3 scripts/seo_audit.py
python3 scripts/deploy_preflight.py
```

For browser tests:

```bash
npm install --prefix site --no-save --no-package-lock playwright
npx --prefix site playwright install chromium
node site/tests/browser.mjs
```

For scraper changes, test a small authorized source subset before full runs: `python scripts/audit_production.py --sources your_source_slug --workers 2 --retries 0`. Record genuine upstream rate limits and empty results separately; do not claim an empty response is a successful scrape. For UI changes, include screenshots of light and dark themes and mobile layouts where relevant. Do not claim a passing check that was not run.

## Pull requests

Include the affected paths, test evidence, known limitations, and whether the change affects data licensing, privacy, SEO or deployment. Do not deploy to production as part of an ordinary contribution.

Keep credentials, virtual environments, local databases, logs, generated builds, browser profiles and personal data out of commits.

Security vulnerabilities should be reported using [SECURITY.md](SECURITY.md), not public issues.
