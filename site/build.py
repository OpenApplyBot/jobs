#!/usr/bin/env python3
"""Dependency-free, static Cloudflare Pages build."""
import html
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import shutil
from urllib.parse import urlsplit
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
OUT = SITE / "dist"
import os
ORIGIN = os.environ.get("SITE_ORIGIN", "https://openapplybot.pages.dev").rstrip("/")
if urlsplit(ORIGIN).scheme != "https" or not urlsplit(ORIGIN).hostname or urlsplit(ORIGIN).path:
    raise SystemExit("SITE_ORIGIN must be an HTTPS origin")
e = lambda s: html.escape(str(s or ""), quote=True)
now = datetime.now(timezone.utc)
cutoff = now-timedelta(days=3)
manifest = json.loads((ROOT/"backend/app/scrapers/manifest.json").read_text())
snapshot = json.loads((ROOT/"data/jobs.json").read_text())
def fresh(job):
    try:
        u = urlsplit(job["url"])
        return (datetime.fromisoformat(job["last_seen"]) >= cutoff and u.scheme=="https"
                and u.hostname and not u.username and not u.password
                and len(job["id"])==24 and all(c in "0123456789abcdef" for c in job["id"]))
    except (KeyError, TypeError, ValueError):
        return False
jobs = [j for j in snapshot["jobs"] if fresh(j)]
jobs.sort(key=lambda j: (j.get("posted_at") or "",j["last_seen"],j["id"]), reverse=True)
# Cap generated detail pages to preserve headroom for Cloudflare's 20k-file limit.
detail_ids = {j["id"] for j in jobs[:14000]}
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir()
shutil.copytree(SITE/"assets", OUT/"assets")
paths = []
def write(path, value):
    file = OUT/path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(value, encoding="utf-8")
def page(title, description, path, body, index=True, script=False):
    canonical = ORIGIN + path
    meta = "" if index else '<meta name="robots" content="noindex,follow">'
    js = '<script type="module" src="/assets/app.js"></script>' if script else ""
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | OpenApplyBot</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(canonical)}">{meta}<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{ORIGIN}/assets/social.svg"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="/assets/logo.svg" type="image/svg+xml"><link rel="stylesheet" href="/assets/style.css">{js}</head><body><a class="skip" href="#main">Skip to content</a><header class="top"><a class="brand" href="/"><img src="/assets/logo.svg" alt="" width="36" height="36">OpenApplyBot</a><nav aria-label="Main"><a href="/">Find jobs</a><a href="/companies/">Companies</a><a href="/?saved=1">Saved</a><a href="/about/">About</a></nav></header><main id="main">{body}</main><footer><strong>OpenApplyBot</strong><span>Independent job discovery. Apply directly with employers.</span><nav aria-label="Footer"><a href="/privacy/">Privacy</a><a href="/about/">About & contact</a><a href="https://github.com/OpenApplyBot/jobs" rel="noopener">GitHub ↗</a></nav></footer></body></html>'''
def emit(path, title, desc, body, index=True, script=False):
    write(path.lstrip("/")+"index.html",page(title,desc,path,body,index,script))
    if index:
        paths.append(path)
def link(j):
    return "/jobs/"+j["id"]+"/" if j["id"] in detail_ids else j["url"]
def cards(rows):
    return "".join(f'<article class="job" data-seen="{e(j["last_seen"])}"><div class="mark" aria-hidden="true">{e(j["company"][:2].upper())}</div><div><p class="company">{e(j["company"])}</p><h3><a href="{e(link(j))}">{e(j["title"])}</a></h3><p class="muted">{e(j.get("location") or "Location not supplied")} · {e(j.get("employment_type") or "Type not supplied")}</p></div><a class="apply" href="{e(j["url"])}" rel="noopener noreferrer">Official listing ↗</a></article>' for j in rows)
def filters():
    return '''<aside class="filters" aria-label="Job filters"><h2>Filters</h2><label for="company">Company</label><select id="company"><option value="">All companies</option></select><label for="location">Location</label><input id="location" placeholder="City or country"><label for="kind">Employment type</label><select id="kind"><option value="">All types</option></select><label for="age">Last observed</label><select id="age"><option value="">Any recent listing</option><option value="24">Last 24 hours</option><option value="48">Last 48 hours</option></select><label class="check"><input type="checkbox" id="saved"> Saved jobs only</label><button id="reset" class="secondary">Clear filters</button><p class="muted small">Unknown fields remain unknown. Check eligibility on the employer's page.</p></aside>'''
count = len(jobs)
last_refresh = e(snapshot.get("generated_at") or "Not yet published")
companies = defaultdict(list)
for j in jobs:
    companies[j["company_slug"]].append(j)
hero = f'''<section class="hero"><div><p class="eyebrow">DIRECT-TO-EMPLOYER JOB SEARCH</p><h1>Find your next<br>opportunity.</h1><p>Discover jobs from company career websites. No sign-up. No application middleman.</p><div class="stats"><span><strong>{count:,}</strong> recent listings</span><span><strong>{len(companies)}</strong> companies with listings</span></div><p class="small">Snapshot: <time id="snapshot-time">{last_refresh}</time></p></div><img src="/assets/hero.svg" width="360" height="240" alt=""></section>'''
body = hero + '''<section class="searchbar" aria-label="Search jobs"><label for="query">Search roles, companies or skills in titles</label><input id="query" type="search" placeholder="e.g. Software engineer, Python, intern"><label for="sort">Sort</label><select id="sort"><option value="new">Newest posted</option><option value="seen">Recently observed</option><option value="title">Title A–Z</option></select></section><div class="layout">''' + filters() + f'''<section class="results" aria-label="Job results"><div class="result-head"><h2>Explore jobs</h2><p id="status" role="status" aria-live="polite">{count:,} listings</p></div><div id="results">{cards(jobs[:20]) if jobs else '<div class="empty"><h3>No recent listings yet</h3><p>The first local scraper publication is pending. No sample jobs are displayed.</p></div>'}</div><div class="pagination"><button id="prev" disabled>Previous</button><span id="page"></span><button id="next" disabled>Next</button></div><noscript><p>Enable JavaScript for search and filters, or browse <a href="/companies/">companies</a>.</p></noscript></section><aside class="sponsor" aria-label="Sponsorship"><div class="ad"><small>SPONSORSHIP</small><h2>Reach job seekers</h2><p>Future advertising space. No ad network is enabled.</p><a href="/about/">Learn more</a></div></aside></div>'''
emit("/", "Find direct company jobs", "Search recent jobs and internships from official company career websites.", body, bool(jobs), True)
company_cards = []
for s in manifest:
    slug=s["slug"]
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in slug):
        continue
    rows=companies[slug]
    label=e(s["company_name"])
    company_cards.append(f'<article class="company-card"><h2><a href="/companies/{slug}/">{label}</a></h2><p>{len(rows)} recent listings</p></article>')
    emit(f"/companies/{slug}/", s["company_name"]+" careers", "Recent observed listings and official career site.",
         f'<div class="content"><a href="/companies/">← Companies</a><h1>{label} careers</h1><p>{len(rows)} recently observed listings. <a href="{e(s["official_careers_url"])}" rel="noopener noreferrer">Official careers ↗</a></p><div class="listing">{cards(rows) or "<p>No recent listings available.</p>"}</div></div>', bool(rows), True)
emit("/companies/","Company directory","Browse monitored employer career sites.",'<div class="content"><h1>Company directory</h1><p>Monitored sources, not hiring guarantees.</p><div class="company-grid">'+ "".join(company_cards)+'</div></div>')
for j in jobs[:14000]:
    emit("/jobs/"+j["id"]+"/",j["title"]+" at "+j["company"],"See the official listing and recently observed job metadata.",
         f'<article class="content detail"><a href="/">← All jobs</a><p class="eyebrow">{e(j["company"])}</p><h1>{e(j["title"])}</h1><p>{e(j.get("location") or "Location not supplied")} · {e(j.get("employment_type") or "Employment type not supplied")}</p><p>Last observed: {e(j["last_seen"][:10])}. Posting date: {e(j.get("posted_at") or "Not supplied")}.</p><p>Read the employer listing for the full description, requirements, deadline and application instructions. Availability may change.</p><a class="apply primary" href="{e(j["url"])}" rel="noopener noreferrer">Open official listing ↗</a></article>', True, True)
emit("/about/","About","How OpenApplyBot collects and presents job listings.",'<div class="content"><h1>About OpenApplyBot</h1><p>Independent discovery of public employer career listings. We show factual metadata and link to the original source, not a guarantee that a role remains open.</p><h2>Corrections and contact</h2><p>Report a listing or propose a source via <a href="https://github.com/OpenApplyBot/jobs/issues">GitHub issues</a>. Do not submit private information there.</p><h2>Sponsorship</h2><p>Advertising will be labeled and separate from organic results. No sponsored ranking is enabled.</p></div>')
emit("/privacy/","Privacy","How the static website uses local storage.",'<div class="content"><h1>Privacy</h1><p>Job filters and saved application statuses operate in your browser. No account is required. Saved data stays in local storage; clear site data to remove it. Hosting providers may process ordinary request logs. External employer sites have their own privacy policies.</p><p>No third-party advertising or analytics scripts are enabled in this build. This policy must be updated before those services are activated.</p></div>')
write("404.html",page("Page not found","Return to current job listings.","/404.html",'<div class="content"><h1>Listing unavailable</h1><p>It may have expired or been removed.</p><a href="/">Browse current listings</a></div>',False))
for i in range(0,len(jobs),500):
    chunk=[dict(j,detail=link(j)) for j in jobs[i:i+500]]
    write(f"data/jobs-{i//500}.json",json.dumps(chunk,ensure_ascii=False,separators=(",",":")))
write("data/index.json",json.dumps(dict(count=count,shards=(count+499)//500,generated_at=snapshot.get("generated_at"))))
write("robots.txt",f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n")
write("sitemap.xml",'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f"<url><loc>{e(ORIGIN+p)}</loc></url>" for p in paths)+"</urlset>")
write("_headers",'''/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'
/data/*
  Cache-Control: public, max-age=300
/assets/*
  Cache-Control: public, max-age=3600
''')
files=[p for p in OUT.rglob("*") if p.is_file()]
if len(files)>19000 or any(p.stat().st_size>24*1024*1024 for p in files):
    raise SystemExit("Static asset budget exceeded; do not deploy")
print(f"Built {count} listings, {len(files)} files; {len(paths)} indexable pages.")
