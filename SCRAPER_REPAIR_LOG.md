# Scraper repair log

This log records code repairs and verification evidence. A source/ATS URL being verified is **not** the same as the Python scraper passing a live run. Do not mark a scraper PASS until the live audit confirms valid job titles and HTTP(S) application URLs.

## Batch 1 — verified ATS board routing / official URL correction

| Manifest rank | Company | Change | Source evidence | Code status | Live scraper test |
|---:|---|---|---|---|---|
| 84 | Figma | Use Greenhouse board token `figma` instead of generic discovery. | https://www.figma.com/careers/ links open roles to https://job-boards.greenhouse.io/figma/ | Updated | Pending self-hosted audit |
| 85 | Canva | Use SmartRecruiters company slug `Canva`; the adapter expects a slug, not a careers URL. | https://careers.smartrecruiters.com/Canva | Updated | Pending self-hosted audit |
| 91 | Asana | Use Greenhouse board token `asana`. | https://boards.greenhouse.io/asana | Updated | Pending self-hosted audit |
| 97 | Grafana Labs | Use Greenhouse board token `grafanalabs`. | https://boards.greenhouse.io/grafanalabs | Updated | Pending self-hosted audit |
| 156 | Publicis Sapient | Replace stale candidate URL with the current official job-search page. Generic discovery still needs a live test and may need a dedicated parser. | https://careers.publicissapient.com/job-search | URL corrected; parser not yet verified | Pending self-hosted audit |
| 257 | Airbnb | Use Greenhouse board token `airbnb`. | https://boards.greenhouse.io/airbnb | Updated | Pending self-hosted audit |
| 258 | Lyft | Use Greenhouse board token `lyft`. | https://boards.greenhouse.io/lyft | Updated | Pending self-hosted audit |
| 420 | Samsara | Use Greenhouse board token `samsara`. | https://boards.greenhouse.io/samsara | Updated | Pending self-hosted audit |
| 491 | Mozilla | Use Greenhouse board token `mozilla`. | https://boards.greenhouse.io/mozilla | Updated | Pending self-hosted audit |

## Test status

- Static Python syntax compilation was run successfully for the Canva, Figma, and Publicis Sapient module source after the first edits.
- The live audit is **not yet complete**: the existing run is stuck in the old `Set up Python` step and checked out a commit from before the updated self-hosted workflow. Do not infer runtime success from the source verification.
- Next step: run the current manual self-hosted audit against the latest `main`, then fix each reported `ERROR`, `EMPTY`, or invalid-row case and rerun the affected scraper.

## December 7, 2026 — latest stored production report

The report at data/reports/2026-12-06.jsonl recorded 115 successful sources out of 152, 37 empty/error/timeout. Fixed source-specific host approval for Netflix, GitHub, Waymo; updated Waymo, CrowdStrike and Darktrace routes using official links; added Applied Materials HTML fallback and Lyft board fallback; xAI now attempts only confirmed SpaceXSI roles from the redirected careers page rather than importing all SpaceX jobs. Generic Greenhouse URL dispatch and filtered-result diagnostics improved. Official URLs were verified, but these changes are not live-scraper PASS evidence. Run the full local audit and retry any remaining failures.

## December 7 — operator audit follow-up

The user-provided live audit retested 39 sources: 9 passed (872 rows), 7 filtered, 7 errors, 15 empty and 1 timeout. Added source-scoped host aliases for LG, TikTok, ByteDance, Slice, LTM and Wells Fargo; corrected Coursera and several official listing routes. Slice's official https://slice.bank.in/careers/open-positions links to Kula; only its tenant path is approved. The official LTM, Wells Fargo, Coursera, Rapid7, Siemens Healthineers, PTC and Moderna careers links are now used as routing candidates. Workday listing retries and repeated-page detection are improved. Audit output now records redacted exception classes, HTTP statuses and rejected host counts, and --failed-only reads latest per-source scrape/audit evidence. These code changes are not a fresh live PASS. Lyft's rejected host still needs actual diagnostic output before any allowlist expansion.

Direct ATS destinations also updated for Illumina, Kyndryl, Qualys and Proofpoint (Workday), and Scaleway (Lever); the employer's public jobs portal is used for Coca-Cola and Bentley. Explicit Lever URLs dispatch directly to the API, including EU boards. These routes must be retested locally before reporting success.

Second local audit: 9/30 passed, 4,769 valid records; 21 unresolved. Lyft returned 147 rows rejected solely for CareerPuck hostname; approve only the verified Lyft job path. Qualcomm/Ericsson use shared structured location parser, avoiding None in string joins; normalize structured location before derived fields. Workday and common HTTP requests stop on 429 rather than hammering the service; Workday pages are paced. Audit distinguishes rate_limited and defaults to two workers. Slice gets a dedicated tenant-scoped Kula parser for generic Apply Now links; Fractal and F5 official Workday URLs configured. All fixes require live retest.

Third local audit (interrupted after 14/21): Qualcomm 100, Slice 40, Lyft 147, Tempus AI 40 verified; seven HTTP 429, three empty, seven not completed. Audit now saves atomic checkpoints per completed source, handles Ctrl+C by cancelling queued/active subprocess work, preserves incomplete reports for --failed-only, and adds --skip-rate-limited. Default audit retries disabled to reduce load. Previous 484f980 checks all passed. No production deployment or database reset.

Fourth local audit: Bentley 40 jobs passed, five empty, three HTTP 429, Sony timeout; checkpoint and Ctrl+C confirmed working. Replaced generic wrappers for Northrop Grumman and PTC with public Eightfold listing pagination (NGC tenant ngc.com; PTC tenant ptc.com); exact user-provided Northrop link recorded. Rapid7 now parses the public paginated job table and UUID detail links. Sony's official jobs.html links to SonyGlobalCareers; Coca-Cola's official careers link redirects to coke Workday; Siemens Healthineers public Workday postings use SHSJB. All three now dispatch directly to Workday, not HTML landing pages. Updated Kyndryl site casing. Source URLs checked against public pages/documentation, but direct API responses could not be tested in this environment; all changes need live retest. Rate limits remain upstream constraints. No deployment.
