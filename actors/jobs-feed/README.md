# OpenApplyBot Jobs Feed

Export factual metadata from employer-direct job listings in the latest published [OpenApplyBot](https://openapplybot.pages.dev/) snapshot. Each matching vacancy produces one dataset row, exportable as JSON or CSV. Employer coverage varies by snapshot.

## Example input

```json
{"query":"engineer","location":"India","remoteOnly":false,"maxResults":20}
```

Combine title and location substring searches, exact company name, remote or internship filters, and an inclusive `firstSeenSince` timestamp with timezone. Searches ignore case. For incremental imports, use the observation timestamp and deduplicate by stable job ID across runs. Choose a limit large enough for the matching window. Results follow the site's feed order. Jobs without a first discovery time are omitted from timestamp-filtered searches.

## Dataset

Each row contains `id`, `title`, `company`, `location`, `work_mode`, `employment_type`, `is_internship`, `apply_url`, `first_seen_at`, and `last_seen_at`. Dates record OpenApplyBot observations. Optional fields may be null. The employer link shows the current availability and application details.

The Actor reads a single deployed snapshot per run. A new snapshot becomes available after the operator's existing scrape, build and Pages deploy succeed. Only jobs observed within three days of the start of a run are eligible. Results can be empty. The Actor log includes the snapshot generation time.

## Operator setup

1. In Apify Console create a Python Actor from a Git repository. Use this repository and the `actors/jobs-feed` directory as the build context on the branch containing this Actor. The Dockerfile and Actor metadata are in that directory. Build and run privately with `{"maxResults":1}`.
2. Review the source terms for the factual fields you intend to sell. To limit exports to particular sources, set the Actor environment variable `OPENAPPLY_SOURCE_SLUGS` to comma-separated employer slugs. An unset variable includes all published sources. An empty value includes none. Confirm a matching row has a direct employer link and the expected observation time.
3. Complete the developer billing and payout profile in Apify Console. Under **Publishing → Monetization** choose pay per event and price `apify-default-dataset-item` as the primary event. Each row is charged automatically. Remove the Actor start event and keep platform costs included for a results-only customer price. Test a capped run and a no-match query, review charges, complete the listing and publish.
4. Continue refreshing [the existing site](https://github.com/OpenApplyBot/jobs). Buyers may schedule recurring Actor runs independently in Apify. Consecutive paid runs can return the same rows. See the repository [NOTICE](https://github.com/OpenApplyBot/jobs/blob/main/NOTICE.md) for the scope of the software license and source content.

For local verification from this directory, install `requirements.txt` in a virtual environment and run `python -m unittest -v`. Use `python main.py` to run with the SDK's local storage. A default run requests up to 100 rows.
