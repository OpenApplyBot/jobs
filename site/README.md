# Static public site

Build from repository root: `python3 site/build.py`. Output: `site/dist`. Preview: `python3 -m http.server 8080 --directory site/dist`.

The static site is independent of Docker, PostgreSQL, Redis, and FastAPI. Only factual job metadata is published. When no recent real jobs exist, the homepage displays five clearly labeled fictional demo records; demo also lives at /demo/. They are excluded from sitemap, live feed, real data and application links. Production public pages load Google AdSense Auto ads with publisher ID ca-pub-1363188339661193; demo, private tracker and local preview do not load the ad script. Configure site approval and consent in AdSense. Job descriptions and JobPosting markup are intentionally omitted until source permissions and Google eligibility are established. Social artwork is SVG; convert it to PNG for reliable social-network previews before launch.

The build caps detail routes at 14,000 and fails before the Pages file/size budget is exceeded. Browser-side search uses 500-record JSON chunks, local saved searches, company watchlists, comparison, CSV and application status. The snapshot uses a conservative 72-hour observed freshness window, not a claim that jobs are closed. Rebuild after successful data updates; do not leave a stale deployment indexed indefinitely. No API requests per visitor.

## Product design and quality checks

The public design kit includes product semantic tokens and guidelines. Browser checks cover discovery, mobile menus, tracker undo and screenshots across both themes. Screenshots and accessibility scan results are CI artifacts; automated scans are not a WCAG certification.

Company icons are optional local assets. Run `python3 scripts/cache_company_icons.py --limit 100` with Pillow installed before publishing, where provider terms permit. Without cached assets, company initials are displayed. The build never downloads icons and visitors never contact the favicon provider. Keep the cached icon count bounded to preserve Cloudflare Pages file headroom.

### Safe local builds

`python3 site/build.py` serializes builds using `site/.dist.lock`, writes to a private staging directory, and replaces `site/dist` only after the complete build passes validation. A failed build leaves the last successful build intact. Deployment holds the same lock while checking and uploading. Run commands with `&&` or `set -e` to avoid deploying old output after a failed build. For smaller static builds use `OPENAPPLY_SOCIAL_MODE=shared python3 site/build.py`.
