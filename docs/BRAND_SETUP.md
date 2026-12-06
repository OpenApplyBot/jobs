# OpenApplyBot brand and press setup

The supplied v1.0 kit is the source of truth: document/orbit/arrow symbol, violet #6246F5, indigo #4338CA, light violet #A99BFF, Inter/system fallback, and tagline “Find your next opportunity.” The site retains pure black dark mode as requested. The base repository includes the supplied vector mark geometry and palette, plus a public press page. The full archive, traced wordmarks, PNGs and PDFs are imported locally because the chat attachment is not directly available to the GitHub connector.

## Import the entire original kit once

```bash
cd ~/code/jobs
python3 scripts/import-brand-kit.py '/path/to/OpenApplyBot-Brand-and-Press-Kit(1).zip'
python3 site/build.py
python3 scripts/seo_audit.py
bash scripts/deploy-pages.sh --check
python3 -m http.server 8080 --directory site/dist
```

Use the original ZIP, not an altered copy. The importer verifies its SHA-256 and extracts all 70 files, including original source art, press PDF, brand guidelines, social assets, tokens and copy. It also copies selected web assets into site/assets/brand. Commit both site/brand-kit and site/assets/brand so subsequent builds on any computer include the kit. Preview /press/, the light/dark navbar and relevant social metadata. Public media files are not included as separate sitemap HTML pages. Assets remain within the build's existing file and size checks. No PWA installability claimed.

For GitHub's own repository social preview, manually upload the included github-social-preview.png in GitHub Settings → General → Social preview. Use original banners for social profiles; do not label promotional artwork as screenshots. Deployment remains manual.
