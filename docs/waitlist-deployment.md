# Private waitlist deployment

The public job site remains static. Only /api/waitlist uses a Pages Function; it returns the public Turnstile site key on GET and accepts registrations on POST. No registration list, email, or count is returned. The database is separate from snapshots, the public repository, and generated assets. Production saving and tracking are gated while accounts are unavailable; the fictional demo remains local.

## One-time production setup

1. In Cloudflare D1 create a database named openapplybot-waitlist. From the repository root run `npx wrangler d1 execute openapplybot-waitlist --remote --file=migrations/waitlist/0001_create_waitlist.sql` (or apply this SQL in the Cloudflare D1 console). Do not recreate or reset this database on subsequent deployments.
2. In Workers & Pages > openapplybot > Settings > Bindings add a D1 binding named WAITLIST_DB to that database. Use a different database for preview deployments.
3. Create a Turnstile widget restricted to openapplybot.pages.dev. Set TURNSTILE_SITE_KEY as a Pages environment variable, and TURNSTILE_SECRET_KEY as an encrypted secret. Configure preview separately if needed. Never commit secrets.
4. Run the usual build and deployment from the repository root: `python3 site/build.py`, then `bash scripts/deploy-pages.sh`. Ensure the root functions directory is included by Wrangler. The generated _routes.json limits Functions to /api/waitlist.
5. Verify GET /api/waitlist returns only the site key; submit the real form twice with a controlled email; verify only one row in the private D1 console; test invalid email, missing consent, invalid token and unavailable binding. Use Cloudflare rate limiting if available. Turnstile is abuse protection, not proof of email ownership.

## Retention and backup

D1 persists across deployments. Do not store registration exports in the public repo or dist. Cloudflare Free Time Travel has limited recovery history; take regular encrypted backups outside the repository, and verify restoration. Do not automatically expire waitlist records while the purpose remains valid; honor deletion/consent withdrawal requests. Do not claim guaranteed permanent storage. The operator must implement backup scheduling and monitoring.
