# ATS coverage and expansion

Reference: https://developer.fantastic.jobs/documentation/supported-ats-sources (60 ATS, checked 2026-12-08). This is a target inventory, not a claim of parity or an integration with Fantastic.jobs.

| Source | OpenApplyBot status |
|---|---|
| adp | Not verified as native; requires source-specific implementation or validated generic fallback |
| applicantpro | Not verified as native; requires source-specific implementation or validated generic fallback |
| ashby | Existing native adapter; employer-specific coverage varies |
| avature | Not verified as native; requires source-specific implementation or validated generic fallback |
| bamboohr | New native adapter; fixture tests, live validation pending |
| brassring | Not verified as native; requires source-specific implementation or validated generic fallback |
| breezy | New native adapter; fixture tests, live validation pending |
| careerplug | Not verified as native; requires source-specific implementation or validated generic fallback |
| comeet | Not verified as native; requires source-specific implementation or validated generic fallback |
| csod | Not verified as native; requires source-specific implementation or validated generic fallback |
| dayforce | Not verified as native; requires source-specific implementation or validated generic fallback |
| deel | Not verified as native; requires source-specific implementation or validated generic fallback |
| dover | Not verified as native; requires source-specific implementation or validated generic fallback |
| eightfold | Existing adapter module; source-specific activation needed |
| firststage | Not verified as native; requires source-specific implementation or validated generic fallback |
| freshteam | Not verified as native; requires source-specific implementation or validated generic fallback |
| gem | Not verified as native; requires source-specific implementation or validated generic fallback |
| gohire | Not verified as native; requires source-specific implementation or validated generic fallback |
| greenhouse | Existing native adapter; employer-specific coverage varies |
| harri | Not verified as native; requires source-specific implementation or validated generic fallback |
| hibob | Not verified as native; requires source-specific implementation or validated generic fallback |
| hirebridge | Not verified as native; requires source-specific implementation or validated generic fallback |
| hirehive | Not verified as native; requires source-specific implementation or validated generic fallback |
| hireology | Not verified as native; requires source-specific implementation or validated generic fallback |
| hiringthing | Not verified as native; requires source-specific implementation or validated generic fallback |
| icims | Not verified as native; requires source-specific implementation or validated generic fallback |
| isolved | Not verified as native; requires source-specific implementation or validated generic fallback |
| jazzhr | Not verified as native; requires source-specific implementation or validated generic fallback |
| jobvite | Not verified as native; requires source-specific implementation or validated generic fallback |
| join.com | Not verified as native; requires source-specific implementation or validated generic fallback |
| kula | Not verified as native; requires source-specific implementation or validated generic fallback |
| lever.co | Existing native adapter; employer-specific coverage varies |
| manatal | Not verified as native; requires source-specific implementation or validated generic fallback |
| oraclecloud | Not verified as native; requires source-specific implementation or validated generic fallback |
| pageup | Not verified as native; requires source-specific implementation or validated generic fallback |
| paradox | Not verified as native; requires source-specific implementation or validated generic fallback |
| paycom | Not verified as native; requires source-specific implementation or validated generic fallback |
| paycor | Not verified as native; requires source-specific implementation or validated generic fallback |
| paylocity | Not verified as native; requires source-specific implementation or validated generic fallback |
| personio | New native adapter; fixture tests, live validation pending |
| phenompeople | Not verified as native; requires source-specific implementation or validated generic fallback |
| pinpoint | Not verified as native; requires source-specific implementation or validated generic fallback |
| polymer | Not verified as native; requires source-specific implementation or validated generic fallback |
| recruitee | Existing native adapter; employer-specific coverage varies |
| recooty | Not verified as native; requires source-specific implementation or validated generic fallback |
| rippling | New native adapter; fixture tests, live validation pending |
| rival | Not verified as native; requires source-specific implementation or validated generic fallback |
| smartrecruiters | Existing native adapter; employer-specific coverage varies |
| softgarden | Not verified as native; requires source-specific implementation or validated generic fallback |
| successfactors | Not verified as native; requires source-specific implementation or validated generic fallback |
| talentreef | Not verified as native; requires source-specific implementation or validated generic fallback |
| taleo | Not verified as native; requires source-specific implementation or validated generic fallback |
| teamtailor | New native adapter; fixture tests, live validation pending |
| trakstar | Not verified as native; requires source-specific implementation or validated generic fallback |
| trinet | Not verified as native; requires source-specific implementation or validated generic fallback |
| ultipro | Not verified as native; requires source-specific implementation or validated generic fallback |
| werecruit | Not verified as native; requires source-specific implementation or validated generic fallback |
| workable | Existing native adapter; employer-specific coverage varies |
| workday | Existing native adapter; employer-specific coverage varies |
| zoho | Not verified as native; requires source-specific implementation or validated generic fallback |

The competitor also advertises Google, Meta, Apple and Amazon, plus LinkedIn, Wellfound and Y Combinator job-board data. Public employer-specific wrappers are not equivalent to full job-board access. Use only authorized feeds; no login bypass, guessing tenants, or scraping restricted job-board data. Existing generic HTML/JSON-LD fallback is not counted as native platform support.

## Expand existing company inventory locally

`python3 scripts/expand_company_sources.py --list`

`python3 scripts/expand_company_sources.py --activate --workers 3 --timeout 180`

This validates dormant repository wrappers, checks public listing URLs against the existing allowlist, and appends only successful candidates to the local manifest. Sources with zero valid jobs remain unactivated. The report is local at ~/.local/share/openapplybot/source-expansion-report.json and survives a job-catalog reset. Review the manifest diff before committing it. Run the usual local scraper afterward. This does not discover the competitor's private employer inventory or use its paid API.

## Data fields

Keep source IDs, URL, employer, title, location, employment type, department, source dates, explicit workplace and structured compensation where available. Raw responses remain local; authorized descriptions and extracted requirements, responsibilities and benefits follow existing source permissions. Unknown values remain unknown. Modified/expired feeds, large-scale employer discovery, full company profiles, and broader enrichment are not complete.
