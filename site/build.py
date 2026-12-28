#!/usr/bin/env python3
"""Dependency-free, static Cloudflare Pages build."""
import html
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
import shutil
from urllib.parse import urlsplit
from collections import defaultdict, Counter
from job_schema import verified_schema, verified_expired
from job_classification import classify, is_internship
from growth_metadata import normalize, word, CITIES, explicitly_paid, eligible_batch, is_offcampus, posted_today
from seo import generate as generate_seo
from versioning import assets as version_assets, json_asset
from snapshot_store import read_snapshot
from shard_search import ShardIndex, SEARCH_FIELDS, compact_rows
from social_cards import card as social_card
from routes import route as canonical_route, links as route_links, redirects
from landing import home, waitlist
from brand_press import publish_kit, press_page
from build_output import BuildOutput
from incremental_cache import IncrementalCache, fingerprint
from email.utils import format_datetime
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

import os
ORIGIN = os.environ.get("SITE_ORIGIN", "https://openapplybot.pages.dev").rstrip("/")
if urlsplit(ORIGIN).scheme != "https" or not urlsplit(ORIGIN).hostname or urlsplit(ORIGIN).path:
    raise SystemExit("SITE_ORIGIN must be an HTTPS origin")
e = lambda s: html.escape(str(s or ""), quote=True)
now = datetime.now(timezone.utc)
cutoff = now-timedelta(days=3)
manifest = json.loads((ROOT/"backend/app/scrapers/manifest.json").read_text())
snapshot = read_snapshot(ROOT/"data")
verified_path=ROOT/"data/active/verified-job-details.json" if (ROOT/"data/active/manifest.json").exists() else ROOT/"data/verified-job-details.json"
verified=json.loads(verified_path.read_text()) if verified_path.exists() else {}
if not isinstance(verified,dict): raise SystemExit("verified-job-details.json must map IDs to verified metadata")
permissions_path=ROOT/"data/source-permissions.json"
permissions=json.loads(permissions_path.read_text()) if permissions_path.exists() else {}
source_by_id={j["id"]:j.get("company_slug") for j in snapshot["jobs"]}
verified={k:v for k,v in verified.items() if not v.get("automatic") or (permissions.get(source_by_id.get(k),{}).get("redistribution_allowed") is True and str(permissions.get(source_by_id.get(k),{}).get("permission_reference","")).strip())}
def fresh(job):
    try:
        u = urlsplit(job["url"])
        return (datetime.fromisoformat(job["last_seen"]) >= cutoff and u.scheme=="https"
                and u.hostname and not u.username and not u.password
                and len(job["id"])==24 and all(c in "0123456789abcdef" for c in job["id"]))
    except (KeyError, TypeError, ValueError):
        return False
domains={s["slug"]:s.get("official_domain","") for s in manifest}
# Curated company metadata is an override layer; the scraper manifest remains the
# source of truth for employer identity and official career URLs.
company_metadata_path=ROOT/"data/company-metadata.json"
company_metadata=json.loads(company_metadata_path.read_text()) if company_metadata_path.exists() else {"schema_version":1,"companies":{}}
if company_metadata.get("schema_version") != 1 or not isinstance(company_metadata.get("companies"),dict):
    raise SystemExit("data/company-metadata.json must use schema_version 1 and a companies object")
def https_url(value, allowed_hosts=()):
    try:
        u=urlsplit(str(value or "").strip())
        host=(u.hostname or "").lower()
        return u.geturl() if u.scheme=="https" and host and not u.username and not u.password and (not allowed_hosts or any(host==h or host.endswith("."+h) for h in allowed_hosts)) else ""
    except ValueError:
        return ""
def company_meta(source):
    override=company_metadata["companies"].get(source["slug"],{})
    domain=domains.get(source["slug"],"")
    website=https_url(override.get("website")) or (https_url("https://"+domain) if re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",domain) else "")
    linkedin=https_url(override.get("linkedin_company"),("linkedin.com",))
    people=[]
    for person in override.get("people",[]) if isinstance(override.get("people",[]),list) else []:
        profile=https_url(person.get("linkedin_url"),("linkedin.com",))
        evidence=https_url(person.get("evidence_url"))
        if profile and re.search(r"/in/[^/]+/?$",urlsplit(profile).path) and evidence and person.get("contact_permission") is True and person.get("verified_at"):
            people.append({"name":str(person.get("name",""))[:120],"role":str(person.get("role",""))[:160],"linkedin_url":profile,"evidence_url":evidence,"verified_at":str(person["verified_at"])[:40]})
    return {"website":website,"linkedin_company":linkedin,"people":people,"last_verified":str(override.get("last_verified",""))[:40]}
company_metadata_index=[]
for source in manifest:
    if source.get("slug"):
        company_metadata_index.append({"slug":source["slug"],"name":source.get("company_name",""),"website":company_meta(source)["website"],"linkedin_company":company_meta(source)["linkedin_company"],"people":company_meta(source)["people"],"last_verified":company_meta(source)["last_verified"]})
def enrich(j):
    row=normalize(classify(j))
    details=verified.get(j["id"],{})
    if details.get("redistribution_allowed") is True and details.get("source_url")==j["url"]:
        for k in ("graduation_batches","paid","off_campus","visa_sponsorship","deadline","experience_text","education_text"):
            if k in details:row[k]=details[k]
        if details.get("datePosted")==j.get("posted_at"):row["posted_date_verified"]=True
    if not row.get("posted_date_verified"):row["posted_at"]=""
    domain=domains.get(row.get("company_slug"),"")
    row["favicon_domain"]=domain if re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",domain) else ""
    return row
from adaptive_batches import ordered_map

eligible_jobs = (j for j in snapshot["jobs"] if fresh(j) and not j.get("demo")
                 and not verified_expired(j, verified.get(j["id"]), now))
# Fork before opening output files or the incremental cache. Workers inherit
# the permission-filtered verification map and return only enriched copies.
jobs = list(ordered_map(enrich, eligible_jobs, stage="site enrichment", context="fork",
                        enabled=os.environ.get("OPENAPPLY_ADAPTIVE_BUILD") == "1"))
jobs.sort(key=lambda j: (j.get("posted_at") or "",j["last_seen"],j["id"]), reverse=True)
# Cap generated detail pages to preserve headroom for Cloudflare's 20k-file limit.
detail_limit = min(14000, max(1000, 13500 - 2*((len(jobs)+499)//500) - 2*((sum(bool(j.get("is_internship")) for j in jobs)+499)//500)))
detail_ids = {j["id"] for j in jobs[:detail_limit]}
build_output=BuildOutput(SITE)
OUT=build_output.output
incremental_cache=IncrementalCache(SITE/'.incremental-build.sqlite3')
shutil.copytree(SITE/"assets", OUT/"assets")
asset_urls=version_assets(SITE/"assets",OUT)
for row in jobs:
    row["favicon_url"]=asset_urls.get("/assets/company-icons/"+row.get("favicon_domain","").lower()+".png","")
full_press=publish_kit(SITE,OUT)
brand_full="/assets/brand/horizontal-primary.svg" in asset_urls and "/assets/brand/horizontal-reverse.svg" in asset_urls
nav_brand=('<img class="lockup-light" src="/assets/brand/horizontal-primary.svg" alt="OpenApplyBot" width="192" height="48"><img class="lockup-dark" src="/assets/brand/horizontal-reverse.svg" alt="OpenApplyBot" width="192" height="48">' if brand_full else '<img src="/assets/logo.svg" alt="" width="36" height="36"><span>OpenApplyBot</span>')
touch_icon='<link rel="apple-touch-icon" href="/assets/brand/icon-180.png">' if "/assets/brand/icon-180.png" in asset_urls else ""
social_urls={}
# Bounded to retain Cloudflare free-plan file headroom; all other pages use the default card.
social_mode=os.environ.get("OPENAPPLY_SOCIAL_MODE","full")
if social_mode not in ("full","shared"):raise SystemExit("OPENAPPLY_SOCIAL_MODE must be full or shared")
shared_social=asset_urls.get("/assets/brand/og-default-dark.png") or social_card(OUT,"Find your next opportunity.","Direct employer listings · Free job discovery","Discover · Apply · Track")
social_job_ids={j["id"] for j in jobs[:750]}
paths = []
seo_metadata = {}
def write(path, value):
    file = OUT/path
    file.parent.mkdir(parents=True, exist_ok=True)
    if str(path).endswith(".html"):
        value=route_links(value)
        for original,versioned in asset_urls.items():
            value=value.replace(original+'"',versioned+'"').replace(original+"'",versioned+"'")
    return build_output.write_text(path, value)
def site_footer(compact=False):
    legal='<div class="footer-legal"><span>© OpenApplyBot · Independent and open source</span><a href="/privacy/">Privacy</a><a href="https://github.com/OpenApplyBot/jobs/blob/main/LICENSE">AGPL-3.0</a><button type="button" class="text-button" id="analytics-settings" hidden>Analytics preferences</button><a href="/about/">Feedback &amp; contact</a><a href="/press/">Press &amp; brand kit</a></div><nav class="representation-switch" aria-label="Choose content format" style="display:flex;justify-content:center;gap:1rem;margin:1.25rem auto;padding:.45rem .7rem;width:max-content;border:1px solid #777;border-radius:.5rem;font:600 .75rem/1.2 ui-monospace,monospace;letter-spacing:.04em"><a href="/" aria-current="page">◉ HUMAN</a><a href="/llms-full.txt">○ MACHINE</a></nav>'
    if compact:
        return '<footer class="site-footer compact-footer"><div class="footer-main compact-footer-main">'+legal+'</div></footer>'
    groups=(
        ("Discover", (("All jobs","/jobs/"),("Internships","/internships/"),("Remote jobs","/jobs/remote/"),("Companies","/companies/"),("Job collections","/explore/"))),
        ("Workspace", (("Saved jobs","/jobs/?saved=1"),("Application tracker","/tracker/"),("Preferences","/settings/"),("Early access","/sign-in/"))),
        ("Resources", (("Career tools","/tools/"),("Hiring insights","/insights/"),("Student resources","/students/"),("Alerts &amp; feeds","/alerts/"),("Open data","/data/"),("Job directory","/job-directory/"),("Unverified listings","/unverified/"))),
        ("OpenApplyBot", (("About &amp; contact","/about/"),("Press &amp; brand kit","/press/"),("GitHub ↗","https://github.com/OpenApplyBot/jobs"),("Sponsor us","mailto:openapplybot@gmail.com"),("RSS","/feed.xml"))),
    )
    columns="".join('<section class="footer-group"><h2>'+name+'</h2>'+"".join('<a href="'+e(url)+'">'+label+'</a>' for label,url in items)+'</section>' for name,items in groups)
    return '<footer class="site-footer"><div class="footer-main"><div class="footer-brand"><a class="brand" href="/">'+nav_brand+'</a><p>Discover opportunities. Apply directly with employers.</p></div>'+columns+'</div>'+legal+'</footer>'

def page(title, description, path, body, index=True, script=False, schema=None):
    canonical = ORIGIN + path
    logical=path[5:] if path.startswith("/jobs/") and canonical_route(path[5:])==path else path
    discovery_page=path in ("/jobs/","/jobs/internships/","/jobs/demo/")
    private=logical.startswith(("/tracker/","/demo/","/tools/","/settings/","/sign-in/"))
    image=ORIGIN+(shared_social or asset_urls["/assets/social.svg"])
    official_card={"/": "og-default-dark.png","/internships/":"internships-og.png","/companies/":"companies-og.png","/tracker/":"tracker-og.png","/press/":"og-default-dark.png"}.get(logical)
    official_image=asset_urls.get("/assets/brand/"+official_card) if official_card else None
    if official_image:image=ORIGIN+official_image
    elif social_mode=="full" and index and (not re.fullmatch(r"/jobs/[0-9a-f]{24}/",path) or path.split("/")[2] in social_job_ids) and not logical.startswith("/job-directory/"):
        if path not in social_urls and len(social_urls)<1200:
            social_urls[path]=social_card(OUT,title,description,"Discover · Apply · Track")
        if social_urls.get(path):image=ORIGIN+social_urls[path]
    jsonld = '<script type="application/ld+json">'+json.dumps(schema,ensure_ascii=False).replace("<","\\u003c")+'</script>' if schema else ""
    meta = "" if index else '<meta name="robots" content="noindex,follow">'
    analytics_token=os.environ.get("OPENAPPLY_ANALYTICS_TOKEN","")
    analytics=""
    if index and analytics_token and re.fullmatch(r"[a-zA-Z0-9_-]{8,128}",analytics_token) and not private:
        analytics=f'<meta name="openapply-analytics-token" content="{e(analytics_token)}"><script defer src="/assets/analytics.js"></script>'
    ads = '<meta name="google-adsense-account" content="ca-pub-1363188339661193">'
    # Only public, substantive content. Do not expose private tracker or resume text to ad code.
    monetized = index and not private and bool(jobs) and (path=="/" or path.startswith(("/internships/","/jobs/","/companies/","/locations/","/skills/","/roles/","/insights/"))) and (not re.fullmatch(r"/jobs/[0-9a-f]{24}/",path) or schema is not None)
    if monetized: ads += '<script defer src="/assets/ads.js"></script>'
    js = '<script defer src="/assets/theme.js"></script><script defer src="/assets/workspace.js"></script><script defer src="/assets/listing-actions.js"></script><script defer src="/assets/preferences.js"></script>' + ('<script type="module" src="/assets/app.js"></script>' if script else "")
    if path=="/":
        site_schema={"@context":"https://schema.org","@graph":[{"@type":"Organization","@id":ORIGIN+"/#organization","name":"OpenApplyBot","url":ORIGIN+"/","logo":ORIGIN+"/assets/logo.svg","email":"openapplybot@gmail.com","founder":{"@id":ORIGIN+"/#om-khalane"},"sameAs":["https://github.com/OpenApplyBot","https://github.com/omkhalane/"]},{"@type":"Person","@id":ORIGIN+"/#om-khalane","name":"Om Khalane","alternateName":"OM KHALANE","url":"https://github.com/omkhalane/","email":"om.khalane.dev@gmail.com","sameAs":["https://github.com/omkhalane/"]},{"@type":"WebSite","@id":ORIGIN+"/#website","name":"OpenApplyBot","url":ORIGIN+"/","publisher":{"@id":ORIGIN+"/#organization"}}]}
        jsonld+='<script type="application/ld+json">'+json.dumps(site_schema,ensure_ascii=False).replace("<","\\u003c")+'</script>'

    sponsor="" if private or discovery_page else '<section class="sponsor-banner" aria-label="Sponsorship"><div><span class="sponsor-label">SPONSORSHIP</span><strong>Reach your next generation of talent.</strong></div><a href="mailto:openapplybot@gmail.com">Sponsor OpenApplyBot · openapplybot@gmail.com ↗</a></section>'
    breadcrumbs=""
    if path!="/" and index and not discovery_page:
        crumbs=[("Home",ORIGIN+"/"),(title,canonical)]
        crumb_schema={"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i,"name":name,"item":url} for i,(name,url) in enumerate(crumbs,1)]}
        jsonld+='<script type="application/ld+json">'+json.dumps(crumb_schema,ensure_ascii=False).replace("<","\\u003c")+'</script>'
        breadcrumbs=f'<nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span><span aria-current="page">{e(title)}</span></nav>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="google-site-verification" content="NczSFqrDJ60L5JSflwFEJ066sAO0MVin0DsfjVDHWW0" /><title>{e(title)} | OpenApplyBot</title><meta name="description" content="{e(description)}"><link rel="canonical" href="{e(canonical)}">{meta}{ads}{analytics}<meta property="og:type" content="website"><meta property="og:site_name" content="OpenApplyBot"><meta property="og:locale" content="en_US"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{e(canonical)}"><meta property="og:image" content="{e(image)}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="OpenApplyBot — Discover, Apply, Track"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(description)}"><meta name="twitter:image" content="{e(image)}"><link rel="describedby" href="/llms.txt"><link rel="alternate" type="application/rss+xml" title="Latest OpenApplyBot jobs" href="/feed.xml"><meta name="theme-color" content="#ffffff"><link rel="icon" href="/assets/logo.svg" type="image/svg+xml">{touch_icon}<link rel="stylesheet" href="/assets/brand/tokens.css"><link rel="stylesheet" href="/assets/style.css"><link rel="stylesheet" href="/assets/product.css">{js}<script defer src="/assets/product.js"></script>{jsonld}</head><body class="{'discovery-page' if discovery_page else 'landing-page' if path=='/' else 'standard-page'}"><a class="skip" href="#main">Skip to content</a><header class="top"><a class="brand" href="/">{nav_brand}</a><button id="mobile-nav-toggle" class="secondary mobile-nav-toggle" type="button" aria-expanded="false" aria-controls="main-nav"><span class="ui-icon" data-icon="menu" aria-hidden="true"></span> Menu</button><nav id="main-nav" aria-label="Main" class="main-nav"><a href="/jobs/">Jobs</a><a href="/internships/">Internships</a><a href="/companies/">Companies</a><details class="nav-group"><summary>Workspace <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></summary><div class="nav-dropdown"><a href="/jobs/?saved=1">Saved jobs</a><a href="/tracker/">Application tracker</a><a href="/settings/">Settings</a></div></details><details class="nav-group"><summary>Resources <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></summary><div class="nav-dropdown"><a href="/off-campus/">Off-campus</a><a href="/insights/">Hiring insights</a><a href="/tools/">Career tools</a><a href="/alerts/">Alerts &amp; feeds</a><a href="/explore/">Job collections</a></div></details><a class="github-star" href="https://github.com/OpenApplyBot/jobs/stargazers" target="_blank" rel="noopener noreferrer" aria-label="Star OpenApplyBot jobs on GitHub"><img src="https://img.shields.io/github/stars/OpenApplyBot/jobs?style=social" alt="GitHub stars"></a><a class="nav-signin" href="/sign-in/">Early access</a><button type="button" id="theme-toggle" class="theme-toggle" aria-label="Switch color theme"><span class="ui-icon" data-icon="moon" aria-hidden="true"></span></button></nav></header><nav class="mobile-bottom" aria-label="Quick navigation"><a href="/"><span class="ui-icon" data-icon="home" aria-hidden="true"></span>Home</a><a href="/jobs/"><span class="ui-icon" data-icon="search" aria-hidden="true"></span>Jobs</a><a href="/companies/"><span class="ui-icon" data-icon="building" aria-hidden="true"></span>Companies</a><a href="/jobs/?saved=1"><span class="ui-icon" data-icon="bookmark" aria-hidden="true"></span>Saved</a><a href="/tracker/"><span class="ui-icon" data-icon="board" aria-hidden="true"></span>Tracker</a></nav><main id="main">{breadcrumbs}{body}<div class="quick share-page" data-share-page{' hidden' if private or discovery_page else ""}><button type="button" data-native-share>Share page ↗</button><a class="secondary" data-whatsapp>WhatsApp</a><a class="secondary" data-telegram>Telegram</a></div>{sponsor}</main>{site_footer(False if path=="/" else discovery_page or private or path.startswith("/jobs/"))}</body></html>'''
# Shared-card mode has no per-page rendering side effects. Fingerprint code,
# resolved assets, public configuration, and all page inputs; the prior file
# is also independently hashed before reuse.
from hashlib import sha256
render_version=fingerprint([[(p.name,sha256(p.read_bytes()).hexdigest()) for p in sorted(SITE.glob("*.py"))],
                            ORIGIN,asset_urls,nav_brand,touch_icon,shared_social,social_mode,bool(jobs),
                            os.environ.get("OPENAPPLY_ANALYTICS_TOKEN","")])
def emit(path, title, desc, body, index=True, script=False, schema=None):
    path=canonical_route(path)
    output_path=path.lstrip("/")+"index.html"
    if social_mode=="shared":
        key=fingerprint([render_version,path,title,desc,body,index,script,schema])
        if not incremental_cache.reuse(build_output,output_path,key):
            digest=write(output_path,page(title,desc,path,body,index,script,schema))
            incremental_cache.remember(output_path,key,digest)
    else:
        write(output_path,page(title,desc,path,body,index,script,schema))
    if index:
        paths.append(path)
        seo_metadata[path]={"title":title,"description":desc}
def link(j):
    return "/jobs/"+j["id"]+"/" if j["id"] in detail_ids else j["url"]
def favicon(j):
    url=j.get("favicon_url","")
    return f'<img class="company-icon" src="{e(url)}" alt="" width="40" height="40" loading="lazy">' if url else ""
def save_button(j):
    public={k:j.get(k) for k in ("id","company","title","url","location","last_seen","employment_type","work_mode","level","skills","compensation","favicon_domain","favicon_url","is_internship","first_seen","posted_at")}
    public["detail"]=link(j)
    return f'<button type="button" class="secondary static-save" data-job="{e(json.dumps(public,ensure_ascii=False))}" aria-pressed="false" hidden>Save job</button>'
# Keep potentially large, authorized descriptions out of the search index.
detail_rows={}
for j in jobs[:detail_limit]:
    d=verified.get(j["id"],{})
    if d.get("redistribution_allowed") is True and d.get("source_url")==j["url"] and isinstance(d.get("description"),str):
        detail_rows[j["id"]]={"description":d["description"][:30000]}
for i in range(0,len(detail_rows),100):
    keys=list(detail_rows)[i:i+100]
    url=json_asset(OUT,f"descriptions-{i//100}.json",{k:detail_rows[k] for k in keys})
    for key in keys:detail_rows[key]["feed"]=url
for j in jobs:
    if j["id"] in detail_rows:j["description_feed"]=detail_rows[j["id"]]["feed"]
# Pin each discovery page to one complete snapshot.
def build_feed(rows,prefix):
    # For the large catalog, default browsing follows discovery order.
    large=len(rows)>10000
    if large:
        rows=sorted(rows,key=lambda j:(j.get("first_seen") or "",j["id"]),reverse=True)
    search=ShardIndex(incremental_cache) if large else None
    files=[]
    search_files=[]
    for i in range(0,len(rows),500):
        batch=rows[i:i+500]
        chunk=[dict(j,detail=link(j)) for j in batch]
        files.append(json_asset(OUT,f"{prefix}-{i//500}.json",chunk,alias=not large))
        if search:
            search.add(batch)
            search_files.append(json_asset(OUT,f"{prefix}-compact-{i//500}.json",compact_rows(batch),alias=False))
    meta=dict(count=len(rows),shards=len(files),files=files,generated_at=snapshot.get("generated_at"),
              oldest_seen=min((j["last_seen"] for j in rows),default=""),
              facets={"company":sorted({j["company"] for j in rows}),"employment_type":sorted({j.get("employment_type") or "" for j in rows})},
              suggestions={"query":[k for k,_ in Counter(v for j in rows for v in [j["title"],*(j.get("skills") or [])] if v).most_common(300)],"location":[k for k,_ in Counter(j.get("city") or j.get("location") for j in rows if j.get("city") or j.get("location")).most_common(300)]})
    if search:
        meta["search"]=search.publish(OUT,prefix)
        meta["search"].update(records=search_files,fields=SEARCH_FIELDS)
    name="index.json" if prefix=="jobs" else "internships-index.json"
    return json_asset(OUT,name,meta)
feed_url=build_feed(jobs,"jobs")
intern_rows=[j for j in jobs if j.get("is_internship") is True]
intern_feed_url=build_feed(intern_rows,"internships")
def cards(rows):
    return "".join(f'<article class="job" data-seen="{e(j["last_seen"])}"><div class="mark" aria-hidden="true">{e(j["company"][:2].upper())}{favicon(j)}</div><div><p class="company">{e(j["company"])}</p><h3><a href="{e(link(j))}">{e(j["title"])}</a></h3><p class="muted">{e(j.get("location") or "Location not supplied")} · {e(j.get("employment_type") or "Type not supplied")}</p></div><div class="actions"><a class="apply primary" href="{e(j["url"])}" rel="noopener noreferrer">Apply ↗</a>{save_button(j)}</div></article>' for j in rows)
def filters():
    return '''<dialog id="filter-panel" class="filters filter-drawer" aria-labelledby="filters-heading"><div class="drawer-head"><h2 id="filters-heading">Job filters</h2><button type="button" id="filter-close" class="icon-button" aria-label="Close filters"><span class="ui-icon" data-icon="x" aria-hidden="true"></span></button></div><div class="drawer-body"><p class="muted">Refine your search using employer-provided information.</p><section class="suggested-filters"><h3>Suggested skills</h3><div id="suggested-skills" class="quick"></div></section><details open><summary>Location &amp; workplace</summary><label for="mode">Workplace</label><select id="mode" multiple size="4"><option value="">Any workplace</option><option value="Remote">Remote</option><option value="Hybrid">Hybrid</option><option value="On-site">On-site</option><option value="Unknown">Not specified</option></select></details><details open><summary>Role &amp; company</summary><label for="kind">Employment type</label><select id="kind" multiple size="4"><option value="">All types</option></select><label for="company">Company</label><select id="company" multiple size="5"><option value="">All companies</option></select><label for="level">Experience</label><select id="level" multiple size="4"><option value="">Any experience</option><option value="Entry level">Entry level</option><option value="Senior">Senior</option><option value="Internship">Internship</option><option value="Unknown">Not specified</option></select><label for="batch">Graduation year</label><select id="batch"><option value="">Any / unknown</option></select><label for="skill">Skill keyword</label><input id="skill" placeholder="Python, React, Java"></details><details open><summary>Freshness</summary><p class="small muted">Choose the options that matter to you. Results update as you change filters.</p><label for="posted-age">Employer posting date (verified)</label><select id="posted-age"><option value="">Any date</option><option value="1">Today (UTC)</option><option value="7">Past week</option><option value="30">Past month</option></select><label for="age">First discovered</label><select id="age"><option value="">Any time</option><option value="1">Last hour</option><option value="24">Last 24 hours</option><option value="72">Last 3 days</option></select><label class="check"><input type="checkbox" id="salary"> Compensation disclosed</label><label class="check"><input type="checkbox" id="offcampus"> Off-campus hiring (employer-confirmed)</label><label class="check"><input type="checkbox" id="visa"> Visa sponsorship (employer-confirmed)</label><label class="check"><input type="checkbox" id="unapplied"> Not yet applied</label><label class="check"><input type="checkbox" id="unviewed"> Not yet viewed</label><label class="check"><input type="checkbox" id="saved"> Saved jobs only</label><label class="check"><input type="checkbox" id="watched"> Watched companies</label></details><p class="muted small">Unknown requirements are not guessed. Always check the employer's listing.</p></div><div class="drawer-foot"><button type="button" id="reset" class="secondary">Reset filters</button><button type="button" id="filter-done" class="primary">Show results</button></div></dialog>'''
count = len(jobs)
last_refresh = e(snapshot.get("generated_at") or "Not yet published")
companies = defaultdict(list)
for j in jobs:
    companies[j["company_slug"]].append(j)
def demo_jobs():
    specs = [
        ("Northstar Studio (demo)", "Software Engineer Intern", "Pune, India", "Internship", "Hybrid", "Internship", ["Python","React"], "₹25,000/month"),
        ("Orbit Labs (demo)", "Junior Backend Developer", "Bengaluru, India", "Full-time", "On-site", "Entry level", ["Java","SQL"], ""),
        ("Cedar Systems (demo)", "Data Analyst Intern", "Mumbai, India", "Internship", "Remote", "Internship", ["SQL","Python"], "₹18,000/month"),
        ("Atlas Garden (demo)", "Senior Frontend Engineer", "Remote", "Full-time", "Remote", "Senior", ["TypeScript","React"], ""),
        ("Maple Works (demo)", "Machine Learning Engineer", "Hyderabad, India", "Contract", "Hybrid", "Unknown", ["Python","PyTorch"], ""),
    ]
    return [dict(id="demo-"+str(i),company=c,company_slug="demo-"+str(i),title=t,location=l,employment_type=k,department="Engineering",work_mode=m,level=lev,skills=skills,compensation=salary,posted_at="",last_seen=now.isoformat(),first_seen=(now-timedelta(hours=i*7)).isoformat(),demo=True,url="",detail="") for i,(c,t,l,k,m,lev,skills,salary) in enumerate(specs)]
demos=[classify(j) for j in demo_jobs()]
demo_feed_url=json_asset(OUT,"demo.json",demos)
def discovery(title, desc, rows, demo=False, scope=""):
    initial = "".join(f'<article class="job"><div class="mark">{e(j["company"][:2])}</div><div><p class="company">DEMO · {e(j["company"])}</p><h3>{e(j["title"])}</h3><p>{e(j["location"])} · {e(j["employment_type"])}</p></div><span class="muted">Example only</span></article>' for j in rows[:5]) if demo else cards(rows[:20])
    if not initial:
        initial='<div class="empty"><h3>No recent listings</h3><p>Browse <a href="/companies/">official company career pages</a> or return after the next scrape.</p></div>'
    new24=sum(1 for j in rows if j.get("first_seen") and j["first_seen"] >= (now-timedelta(hours=24)).isoformat())
    banner='<div class="demo-banner" role="note"><strong>Demo mode</strong> · 5 fictional jobs for testing. These are not real vacancies; application links are disabled.</div>' if demo else ''
    return f'''{banner}<section class="intro"><div><p class="eyebrow">OPENAPPLYBOT / DISCOVER</p><h1>{e(title)}</h1><p>{e(desc)}</p></div><div class="freshness"><span class="dot"></span>{'Sample dataset' if demo else 'Snapshot: '+last_refresh}</div></section>
<section class="searchbar" aria-label="Search jobs"><label for="query">Search jobs</label><input id="query" type="search" list="query-suggestions" autocomplete="off" placeholder="Search title, skill, company…"><datalist id="query-suggestions"></datalist><label for="location">Location</label><input id="location" placeholder="City, region or country" list="location-suggestions"><datalist id="location-suggestions"></datalist><label for="sort">Sort by</label><select id="sort"><option value="relevance">Best match</option><option value="new">Newest posted</option><option value="discovery">Newly discovered</option><option value="seen">Recently observed</option><option value="title">Title A–Z</option></select></section><div class="recent-searches" id="recent-searches" aria-label="Recent searches"></div>
<div class="quick filter-strip" aria-label="Quick filters"><button type="button" data-filter-jump="posted-age">Date posted <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></button><button type="button" data-filter-jump="company">Company <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></button><button type="button" data-filter-jump="mode">Workplace <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></button><button type="button" data-filter-jump="level">Experience <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></button><button type="button" data-filter-jump="kind">Employment type <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></button><button id="filter-toggle" class="mobile-filter all-filters" aria-expanded="false" aria-controls="filter-panel"><span class="ui-icon" data-icon="filters" aria-hidden="true"></span>All filters</button><button data-quick="internship">Internships</button><button data-quick="entry">Entry level</button><button data-quick="remote">Remote</button><button data-quick="india">India</button><button data-quick="today">New today</button></div><details class="search-utilities"><summary>Search options <span class="ui-icon" data-icon="chevron-down" aria-hidden="true"></span></summary><div class="quick"><button id="share-search">Share search</button><button id="since-visit">New since last visit</button><button id="restore-hidden" type="button" hidden>Restore hidden jobs</button></div></details>
<div class="overview-grid" aria-label="Snapshot overview"><button class="overview-stat" data-age=""><span>Recent listings</span><strong>{len(rows):,}</strong><small>Browse all</small></button><button class="overview-stat" data-age="24"><span>Newly discovered</span><strong>{new24:,}</strong><small>Last 24 hours</small></button><a class="overview-stat" href="/companies/"><span>Companies</span><strong>{len(set(j["company"] for j in rows))}</strong><small>{'Sample employers' if demo else 'With recent listings'}</small></a><a class="overview-stat" href="{"/demo/tracker/" if demo else "/tracker/"}"><span>Your workspace</span><strong id="saved-count">0</strong><small>Saved applications</small></a></div>
{filters()}<div id="active-filters" class="active-filters" aria-label="Active filters"></div><div class="layout job-workspace"><section class="results" aria-label="Job results"><div class="result-head"><div><h2>Search results</h2><p id="status" role="status" aria-live="polite">{len(rows):,} {'demo' if demo else 'recent'} listings</p></div><div class="quick"><button id="export">Export CSV</button><button id="compare" disabled>Compare (0)</button></div></div><div id="results" data-scope="{e(scope)}" data-demo="{1 if demo else 0}" data-worker="{asset_urls["/assets/search-worker.js"]}" data-catalog-worker="{asset_urls["/assets/catalog-worker.js"]}" data-feed="{demo_feed_url if demo else intern_feed_url if scope=="internship" else feed_url}">{initial}</div><div class="pagination"><button id="prev" disabled>Previous</button><span id="page"></span><button id="next" disabled>Next</button></div><noscript><p>JavaScript is needed for interactive filters. Browse <a href="/companies/">companies</a>.</p></noscript><div class="search-save-bar"><span>Save this search on your device</span><button id="save-search" role="switch" aria-checked="false" aria-label="Save this search"><span></span></button></div></section><aside id="desktop-preview" class="detail-pane" aria-label="Selected opportunity"><p class="muted">Select an opportunity to see its details.</p></aside></div><aside class="sponsor discovery-resources"><section class="workspace"><h2>Saved searches</h2><div id="searches"></div><p class="small muted">Stored on this device.</p></section><section class="workspace"><h2>Company watchlist</h2><div id="watchlist"></div></section><section class="workspace"><h2>Explore more</h2><a href="/internships/">Internship hub ↗</a><a href="/insights/">Hiring insights ↗</a><a href="/tools/">Career tools ↗</a><a href="/feed.xml">RSS feed ↗</a><a href="/explore/">All job collections ↗</a></section></aside><dialog id="comparison"><div class="panel-title"><h2>Compare opportunities</h2><button id="close-compare">Close</button></div><div id="compare-content"></div></dialog><dialog id="job-preview" aria-labelledby="preview-title"><div class="panel-title"><h2 id="preview-title">Opportunity</h2><button id="close-preview">Close</button></div><div id="preview-body"></div></dialog>'''
emit("/", "Find your next opportunity", "Discover employer-direct jobs, internships and free application tracking.", home(count,len(companies),snapshot.get("generated_at") or "Not yet published",cards(jobs[:6]))+'<script defer src="/assets/legacy-search.js"></script>', True)
emit("/jobs/", "Discover jobs", "Search recently observed employer vacancies and manage opportunities.", discovery("Discover jobs", "Search direct employer opportunities.", jobs, False), True, True)
emit("/sign-in/", "Early access", "Request an invitation for upcoming advanced job search features.", waitlist()+'<script defer src="/assets/waitlist.js"></script>',False)
emit("/demo/", "Interactive demo", "Five fictional listings for testing only.", discovery("Explore the demo.", "Test filters, saves, comparisons and the application tracker.", demos, True), False, True)
write("_redirects",redirects())
tracker_shell="<section class=\"tracker-shell\" id=\"tracker\" data-demo=\"{demo}\"><div class=\"intro\"><div><p class=\"eyebrow\">YOUR WORKSPACE</p><h1>Application tracker</h1><p>Organize every opportunity, from saved to offer. Private on this device. Export a backup before clearing browser storage.</p></div><a class=\"secondary\" href=\"{browse}\">Browse jobs ↗</a></div><div id=\"tracker-summary\" class=\"tracker-summary\" aria-label=\"Application summary\"></div><div class=\"tracker-toolbar\"><div class=\"seg\"><button id=\"board-view\" aria-pressed=\"true\">Board</button><button id=\"list-view\" aria-pressed=\"false\">List</button></div><label class=\"check\"><input id=\"needs-you\" type=\"checkbox\"> Needs attention</label><label class=\"tracker-search\">Search applications<input id=\"tracker-search\" type=\"search\" placeholder=\"Company or role\"></label><button id=\"add-application\" class=\"primary\">Add application</button></div><p id=\"tracker-count\" role=\"status\" class=\"muted\"></p><p id=\"tracker-feedback\" role=\"status\"></p><button id=\"tracker-undo\" class=\"secondary\" type=\"button\" hidden>Undo last change</button><div id=\"tracker-board\" class=\"tracker-board\" aria-label=\"Application stages\"></div><dialog id=\"tracker-edit\" aria-labelledby=\"edit-title\"><form id=\"tracker-form\"><div class=\"panel-title\"><h2 id=\"edit-title\">Application details</h2><button type=\"button\" id=\"edit-close\">Close</button></div><label for=\"edit-company\">Company</label><input id=\"edit-company\" required maxlength=\"200\"><label for=\"edit-role\">Role</label><input id=\"edit-role\" required maxlength=\"300\"><label for=\"edit-url\">Official listing URL (optional)</label><input id=\"edit-url\" type=\"url\" placeholder=\"https://...\"><label for=\"edit-stage\">Stage</label><select id=\"edit-stage\"></select><label for=\"edit-followup\">Follow-up date</label><input id=\"edit-followup\" type=\"date\"><label for=\"edit-notes\">Private notes</label><textarea id=\"edit-notes\" rows=\"5\"></textarea><div class=\"tracker-dialog-actions\"><button type=\"button\" id=\"edit-delete\" class=\"secondary\">Remove</button><button type=\"submit\" class=\"primary\">Save changes</button></div></form></dialog></section><script type=\"module\" src=\"/assets/tracker.js\"></script>"
for route,demo_flag in (("/tracker/",False),("/demo/tracker/",True)):
    shell=tracker_shell.replace("{demo}","1" if demo_flag else "0").replace("{browse}","/demo/" if demo_flag else "/jobs/")
    emit(route,"Application tracker","Private browser-based application management.",shell,False)
def hub(path,title,description,rows):
    emit(path,title,description,f'<div class="content"><p class="eyebrow">EXPLORE OPPORTUNITIES</p><h1>{e(title)}</h1><p>{e(description)}</p><p>{len(rows):,} recently observed listings · <a href="/jobs/">Advanced filters</a></p><div class="listing">{cards(rows[:200]) or "<p>No recent matching listings.</p>"}</div></div>',len(rows)>=3,True)
internships=[j for j in jobs if is_internship(j)]
emit("/internships/","Internships","Find recently observed internships and check eligibility directly with the employer.",discovery("Find internships.","Discover genuine internship roles and filter by company, location and skills.",internships,False,"internship"),len(internships)>=3,True)
hub("/jobs/remote/","Remote jobs","Roles with remote workplace explicitly identified in listing metadata.",[j for j in jobs if j.get("work_mode")=="Remote"])
hub("/jobs/india/","Jobs in India","Explore recent roles with India in employer-supplied location.",[j for j in jobs if j.get("country")=="India"])
hub("/jobs/entry-level/","Entry-level jobs","Roles with entry-level titles; verify actual experience requirements.",[j for j in jobs if j.get("level")=="Entry level"])
# Generate limited, useful location and skill pages only when backed by enough real jobs.
for city in CITIES:
    rows=[j for j in jobs if j.get("city")==city]
    if len(rows)>=5: hub("/locations/"+city.lower()+"/",f"Jobs in {city}",f"Recent listings with {city} in employer-supplied locations.",rows)
for skill in ("Python","Java","React","TypeScript","SQL","C++"):
    rows=[j for j in jobs if skill.lower() in [s.lower() for s in j.get("skills",[])]]
    if len(rows)>=5: hub("/skills/"+skill.lower().replace("+","p")+"/",f"{skill} jobs",f"Recent listings mentioning {skill} in public metadata.",rows)
for role,pattern in (("software-engineering",r"\bsoftware engineer\b"),("backend",r"\bback.end\b"),("frontend",r"\bfront.end\b"),("data-analytics",r"\bdata analyst\b"),("machine-learning",r"\bmachine learning\b")):
    rows=[j for j in jobs if re.search(pattern,j["title"],re.I)]
    if len(rows)>=5: hub("/roles/"+role+"/",role.replace("-"," ").title()+" jobs","Explore relevant job titles from monitored career pages.",rows)
# Search-intent collections require real evidence, not guessed eligibility.
for city in CITIES:
    rows=[j for j in internships if j.get("city")==city]
    if len(rows)>=5:hub("/internships/"+city.lower()+"/",f"Internships in {city}","Recently observed internship listings in this city.",rows)
    rows=[j for j in jobs if j.get("city")==city and re.search(r"\bsoftware engineer\b",j["title"],re.I)]
    if len(rows)>=5:hub("/jobs/software-engineer/"+city.lower()+"/",f"Software engineer jobs in {city}","Recent software engineering listings in this city.",rows)
for year in range(now.year,now.year+4):
    rows=[j for j in internships if eligible_batch(j,year)]
    if len(rows)>=5:hub(f"/internships/{year}-batch/",f"Internships for {year} batch","Employer explicitly specifies this graduation batch.",rows)
    rows=[j for j in jobs if is_offcampus(j) and eligible_batch(j,year)]
    if len(rows)>=5:hub(f"/off-campus/{year}-batch/",f"Off-campus jobs for {year} batch","Employer explicitly specifies off-campus hiring and this batch.",rows)
for path,title,desc,rows in [
    ("/internships/paid/","Paid internships","Employer explicitly discloses paid status.",[j for j in internships if explicitly_paid(j)]),
    ("/jobs/freshers/india/","Entry-level and fresher jobs in India","Entry-level title signals; check employer eligibility.",[j for j in jobs if j.get("country")=="India" and j.get("level")=="Entry level"]),
    ("/jobs/python/remote/","Remote Python jobs","Remote roles mentioning Python.",[j for j in jobs if j.get("work_mode")=="Remote" and "Python" in j.get("skills",[])]),
    ("/jobs/posted-today/","Jobs posted today","Only genuine, verified employer posting dates (UTC).",[j for j in jobs if posted_today(j,now)]),
    ("/jobs/visa-sponsorship/","Visa sponsorship jobs","Explicit employer visa sponsorship information; verify conditions.",[j for j in jobs if j.get("visa_sponsorship") is True]),
    ("/off-campus/","Off-campus jobs","Explicit off-campus hiring notices.",[j for j in jobs if is_offcampus(j)]),
]:
    hub(path,title,desc,rows)
def history_panel():
    days={}
    for path in sorted({p.name:p for p in [*(ROOT/"data/reports").glob("*.jsonl"), *(ROOT/"data/active/reports").glob("*.jsonl")]}.values(),key=lambda p:p.name)[-90:]:
        for line in path.read_text().splitlines():
            try:
                report=json.loads(line)
                day=report["finished_at"][:10]
                days[day]=(int(report["published"]),int(report["successful"]),int(report["sources"]))
            except (KeyError,TypeError,ValueError):
                continue
    if not days:
        return '<section class="workspace"><h2>Historical observations</h2><p>History appears after local scrape reports are published.</p></section>'
    return '<section class="workspace"><h2>Recent daily snapshots</h2><p>Last recorded run per UTC day; coverage can vary.</p>'+''.join(f'<div class="metric-row"><span>{e(d)}</span><span>{v[0]:,} listings · {v[1]}/{v[2]} sources returned jobs</span></div>' for d,v in sorted(days.items(),reverse=True)[:30])+'</section>'
def breakdown(title, values):
    counts=Counter(v for v in values if v)
    peak=max(counts.values(),default=1)
    rows="".join(f'<li class="insight-row"><div><span>{e(k)}</span><strong>{v:,}</strong></div><meter min="0" max="{peak}" value="{v}" aria-label="{e(k)}: {v} listings"></meter></li>' for k,v in counts.most_common(12))
    return '<section class="workspace insight-card"><h2>'+e(title)+'</h2>'+('<ol class="insight-bars">'+rows+'</ol>' if rows else '<p class="muted">No metadata available.</p>')+'</section>'
emit("/insights/","Hiring insights","Snapshot analytics for monitored sources, not the entire market.",f'<div class="content"><h1>Hiring insights</h1><p class="muted">Listings updated: {last_refresh}</p><div class="insight-summary"><div><strong>{len(jobs):,}</strong><span>Observed listings</span></div><div><strong>{len({j["company"] for j in jobs}):,}</strong><span>Employers</span></div><div><strong>{len(internships):,}</strong><span>Internships</span></div></div><p>Counts reflect recently observed listings from our tracked sources. A falling count does not establish layoffs or closures.</p><div class="insight-grid">{breakdown("Employers by observed jobs",[j["company"] for j in jobs])}{breakdown("Countries (identified)",[j.get("country") for j in jobs])}{breakdown("Employment types",[j.get("employment_type") for j in jobs])}{breakdown("Mentioned skills",[s for j in jobs for s in j.get("skills",[])])}</div>{history_panel()}</div>',bool(jobs))
emit("/tools/","Free career tools","Private local keyword matching and compensation conversions.",'''<div class="content"><h1>Career tools</h1><div class="tool-grid"><a href="/tools/resume-checker/"><span class="ui-icon" data-icon="file" aria-hidden="true"></span><h2>Resume checker</h2><p>Compare keywords with a job description.</p></a><a href="/tools/ctc-calculator/"><span class="ui-icon" data-icon="calculator" aria-hidden="true"></span><h2>CTC calculator</h2><p>Estimate monthly take-home from annual CTC.</p></a><a href="/tools/salary-converter/"><span class="ui-icon" data-icon="calculator" aria-hidden="true"></span><h2>Salary converter</h2><p>Convert annual gross compensation to monthly and hourly pay.</p></a></div><p>No uploads, account or AI API required. Results are estimates, not employer screening scores.</p><section class="workspace"><h2>Resume keyword match</h2><div class="resume-grid"><div><label for="resume">Resume text</label><textarea id="resume" rows="7" placeholder="Paste resume text (stays here)"></textarea></div><div><label for="jd">Job description</label><textarea id="jd" rows="7" placeholder="Paste target job description"></textarea></div></div><button class="primary" id="match">Analyze overlap</button><p id="match-output" role="status"></p></section><section class="workspace"><h2>Salary converter</h2><label for="annual">Annual gross compensation</label><input id="annual" type="number" min="0" step="any" placeholder="600000"><label for="hours">Weekly hours</label><input id="hours" type="number" min="1" max="168" value="40"><button id="salary-calc" class="primary">Calculate</button><p id="salary-output" role="status"></p></section></div>''',True,True)
resume_tool='<div class="content"><h1>Free resume keyword checker</h1><p>Compare a resume with a job description. Text stays in your browser; this is not an ATS score.</p><section class="workspace"><div class="resume-grid"><div><label for="resume">Resume text</label><textarea id="resume" rows="7"></textarea></div><div><label for="jd">Job description</label><textarea id="jd" rows="7"></textarea></div></div><button id="match" class="primary">Analyze overlap</button><p id="match-output" role="status"></p></section></div>'
emit("/tools/resume-checker/","Free resume keyword checker","Compare resume keywords with a job description privately.",resume_tool,True,True)
emit("/tools/ctc-calculator/","CTC to take-home calculator","Estimate monthly take-home using your own deductions, not guessed taxes.",'<div class="content"><h1>CTC to take-home calculator</h1><p>Enter annual CTC and actual annual employer-side contributions, bonus excluded from monthly pay, and employee deductions including taxes. This is arithmetic, not tax advice.</p><section class="workspace"><label for="ctc">Annual CTC (INR)</label><input id="ctc" type="number" min="0"><label for="ctc-employer">Employer contributions / noncash benefits (annual INR)</label><input id="ctc-employer" type="number" min="0" value="0"><label for="ctc-bonus">Annual variable bonus excluded from monthly pay</label><input id="ctc-bonus" type="number" min="0" value="0"><label for="ctc-deduct">Annual employee deductions, including tax</label><input id="ctc-deduct" type="number" min="0" value="0"><button id="ctc-calc" class="primary">Calculate</button><p id="ctc-output" role="status"></p></section></div>',True,True)
emit("/tools/salary-converter/","Salary converter","Convert annual gross pay to monthly and hourly gross pay.",'<div class="content"><h1>Salary converter</h1><section class="workspace"><label for="annual">Annual gross compensation</label><input id="annual" type="number" min="0"><label for="hours">Weekly hours</label><input id="hours" type="number" value="40" min="1" max="168"><button id="salary-calc" class="primary">Calculate</button><p id="salary-output" role="status"></p></section></div>',True,True)
emit("/data/","Open job data","Public factual job metadata and RSS feeds.",'<div class="content"><h1>Open job data</h1><p>Use the <a href="/feed.xml">RSS feed</a> or <a href="/data/index.json">snapshot index</a> to follow recently observed listings. No personal data or raw scraper responses. Review original source terms before redistribution.</p><p><a href="https://github.com/OpenApplyBot/jobs/tree/main/data">GitHub data and reports ↗</a> · <a href="https://github.com/OpenApplyBot/jobs/tree/main/data/history">Historical job archives ↗</a></p></div>')
feed_items="".join(f"<item><title>{e(j['title']+' at '+j['company'])}</title><link>{e(ORIGIN+link(j) if link(j).startswith('/') else link(j))}</link><guid isPermaLink=\"false\">{e(j['id'])}</guid><description>{e(j.get('location') or 'Location not supplied')}</description><pubDate>{e(format_datetime(datetime.fromisoformat(j['first_seen'])))}</pubDate></item>" for j in sorted([x for x in jobs if x.get("first_seen")],key=lambda x:x["first_seen"],reverse=True)[:100])
write("feed.xml",'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>OpenApplyBot discoveries</title><link>'+e(ORIGIN)+'</link><description>Newly discovered official job metadata</description>'+feed_items+'</channel></rss>')
def rss(name,rows,path):
    items=[]
    for j in rows[:50]:
        if j.get("demo"):continue
        url=link(j)
        if url.startswith("/"):url=ORIGIN+url
        items.append(f'<item><title>{e(j["title"]+" at "+j["company"])}</title><link>{e(url)}</link><guid isPermaLink="false">{e(j["id"])}</guid><description>{e(j.get("location") or "Location not supplied")}</description></item>')
    write(path,'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>'+e(name)+'</title><link>'+e(ORIGIN)+'</link><description>Recently observed employer listings; verify availability.</description>'+''.join(items)+'</channel></rss>')
feed_groups=[("internships","Internships",internships),("freshers","Entry-level roles",[j for j in jobs if j.get("level")=="Entry level"]),("india","India jobs",[j for j in jobs if j.get("country")=="India"]),("remote","Remote jobs",[j for j in jobs if j.get("work_mode")=="Remote"])]
for slug,title,rows in feed_groups:rss(title,rows,"feeds/"+slug+".xml")
hub("/internships/latest/","Latest 50 internships","Up to 50 recently observed internships; sorted by employer posting date when supplied.",internships[:50])
hub("/jobs/freshers/latest/","Latest entry-level jobs","Recent entry-level roles; verify employer eligibility.",[j for j in jobs if j.get("level")=="Entry level"][:50])
feed_links="".join('<li><a href="/feeds/'+slug+'.xml">'+e(title)+' RSS</a></li>' for slug,title,rows in feed_groups)
emit("/alerts/","Job alerts and RSS feeds","Subscribe to public category feeds or watch employers in your browser.",'<div class="content"><h1>Job alerts and RSS feeds</h1><p>Use any RSS reader for automatic updates. Saved searches and company watchlists are private on this device; revisit to discover new jobs. No email account required.</p><ul>'+feed_links+'</ul><p>Company feeds are linked on individual employer pages.</p><a href="/jobs/?watched=1">View watched companies</a></div>')
emit("/students/","Student opportunity resources","Share free employer-direct internship collections with placement cells.",'<div class="content"><h1>Student opportunity resources</h1><p>Independent resource for colleges; not affiliated with any institution.</p><p><a href="/internships/latest/">Latest internships</a> · <a href="/jobs/freshers/latest/">Entry-level jobs</a> · <a href="/off-campus/">Off-campus listings</a></p><h2>Embed on your college website</h2><p>Copy this simple link into your own HTML. It works without scripts or third-party tracking.</p><pre class="embed-code">'+e('<a href="'+ORIGIN+'/jobs/internships/latest/">Latest employer-direct internships — OpenApplyBot</a>')+'</pre><p>Contact <a href="mailto:openapplybot@gmail.com">openapplybot@gmail.com</a> for corrections or partnerships.</p></div>')
company_cards = []
for s in manifest:
    slug=s["slug"]
    if not slug or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in slug):
        continue
    rows=companies[slug]
    label=e(s["company_name"])
    meta=company_meta(s)
    logo=asset_urls.get("/assets/company-icons/"+domains.get(slug,"").lower()+".png","")
    logo_html=f'<img class="company-logo" src="{e(logo)}" alt="" loading="lazy" width="44" height="44">' if logo else '<span class="company-logo-fallback" aria-hidden="true">🏢</span>'
    company_links=(f'<a href="{e(meta["website"])}" rel="noopener noreferrer">Official website ↗</a>' if meta["website"] else '')+(f' <a href="{e(meta["linkedin_company"])}" rel="noopener noreferrer">LinkedIn ↗</a>' if meta["linkedin_company"] else '')
    company_cards.append(f'<article class="company-card" data-listing-count="{len(rows)}">{logo_html}<h2><a href="/companies/{slug}/">{label}</a></h2><p>{len(rows)} recent listings</p>{company_links}</article>')
    emit(f"/companies/{slug}/", s["company_name"]+" careers", "Recent observed listings and official career site.",
         f'<div class="content"><a href="/companies/">← Companies</a><header class="company-profile-head">{logo_html}<div><h1>{label} careers</h1><p>{len(rows)} recently observed listings.</p></div></header><nav class="company-links"><a href="{e(s["official_careers_url"])}" rel="noopener noreferrer">Official careers ↗</a>{company_links} <a href="/feeds/company-{slug}.xml">RSS alerts ↗</a></nav>'+(''.join(f'<section class="people-to-contact"><h2>People to connect with</h2>'+''.join(f'<p><a href="{e(person["linkedin_url"])}" rel="noopener noreferrer">{e(person["name"] or "Verified professional")}</a> · {e(person["role"])} <small>Verified {e(person["verified_at"])}</small></p>' for person in meta["people"])+'</section>' if meta["people"] else '')+f'<div class="insight-grid">{breakdown("Observed locations",[j.get("location") for j in rows])}{breakdown("Mentioned skills",[skill for j in rows for skill in j.get("skills",[])])}</div><div class="listing">{cards(rows[:200]) or "<p>No recent listings available.</p>"}</div></div>', len(rows)>=3, True)
    rss(s["company_name"]+" jobs",rows,"feeds/company-"+slug+".xml")
    company_interns=[j for j in rows if is_internship(j)]
    india_rows=[j for j in rows if j.get("country")=="India"]
    if len(india_rows)>=5:hub(f"/companies/{slug}/india/",s["company_name"]+" jobs in India","Employer listings with Indian locations.",india_rows)
    if len(company_interns)>=5:
        hub(f"/companies/{slug}/internships/",s["company_name"]+" internships","Recently observed internships at this employer.",company_interns)
write("data/companies.json",json.dumps({"generated_at":now.isoformat(),"companies":company_metadata_index},ensure_ascii=False,separators=(",",":")))
emit("/companies/","Company directory","Browse monitored employer career sites.",'<div class="content"><h1>Company directory</h1><p>Monitored sources, not hiring guarantees.</p><label for="company-directory-search">Find an employer</label><input id="company-directory-search" type="search" placeholder="Search company name"><label class="check"><input type="checkbox" id="company-active-only"> Only employers with recent listings</label><p id="company-directory-count" role="status"></p><div class="company-grid">'+ "".join(company_cards)+'</div></div>')
eligible_urls=[]
for j in jobs[:detail_limit]:
    path="/jobs/"+j["id"]+"/"
    schema=verified_schema(j,verified.get(j["id"]),now)
    role_terms=set(re.findall(r"[a-z0-9+#]+",j["title"].lower()))-{"the","and","for","a","of","in","at","i","ii","iii","senior","junior"}
    candidates=[]
    for r in companies[j["company_slug"]][:100]:
        if r["id"]==j["id"]:continue
        overlap=len(role_terms.intersection(re.findall(r"[a-z0-9+#]+",r["title"].lower())))
        shared=len(set(j.get("skills",[])).intersection(r.get("skills",[])))
        if overlap or shared:candidates.append((overlap*3+shared,r["id"],r))
    related=[x[2] for x in sorted(candidates,key=lambda x:(-x[0],x[1]))[:3]]
    evidence_labels=[]
    if j.get("graduation_batches"):evidence_labels.append("Graduation batches: "+", ".join(map(str,j["graduation_batches"])))
    if j.get("paid") is True:evidence_labels.append("Paid internship explicitly disclosed")
    if j.get("visa_sponsorship") is True:evidence_labels.append("Visa sponsorship explicitly disclosed; verify conditions")
    if j.get("off_campus") is True:evidence_labels.append("Off-campus hiring")
    if j.get("deadline"):evidence_labels.append("Deadline: "+str(j["deadline"]))
    evidence_html="".join("<li>"+e(x)+"</li>" for x in evidence_labels)
    related_html="".join('<li><a href="'+e(link(r))+'">'+e(r["title"])+'</a></li>' for r in related)
    extra_metadata=" · ".join(e(x) for x in (j.get("work_mode"),j.get("level"),j.get("compensation"),", ".join(j.get("skills",[]))) if x and x!="Unknown")
    detail=f'<h2>Employer description</h2><div class="description">{e(detail_rows[j["id"]]["description"])}</div>' if j["id"] in detail_rows else '<p>Read the employer listing for the full description, requirements, deadline and application instructions. Availability may change.</p>'
    if schema:
        address=schema["jobLocation"]["address"]
        detail+=f'<p>Verified location: {e(address["addressLocality"])}, {e(address["addressCountry"])}</p>'
        if schema.get("validThrough"): detail+=f'<p>Application expiry: {e(schema["validThrough"])}</p>'
        eligible_urls.append(ORIGIN+path)
    description=f'{j["title"]} at {j["company"]} — {j.get("location") or "location not specified"}. {j.get("employment_type") or "Employment type not specified"}. View the official employer listing.'
    company_source=next((source for source in manifest if source.get("slug")==j.get("company_slug")),None)
    job_meta=company_meta(company_source) if company_source else {"website":"","linkedin_company":"","people":[]}
    job_logo_html=f'<img src="{e(j.get("favicon_url"))}" alt="" width="56" height="56" loading="lazy">' if j.get("favicon_url") else ""
    job_company_links=(f'<a href="{e(job_meta["website"])}" rel="noopener noreferrer">Company website ↗</a>' if job_meta["website"] else "")+(f' <a href="{e(job_meta["linkedin_company"])}" rel="noopener noreferrer">LinkedIn ↗</a>' if job_meta["linkedin_company"] else "")
    emit(path,j["title"]+" at "+j["company"],description,
         f'<article class="content detail"><a href="/jobs/">← All jobs</a><header class="job-company-head">{job_logo_html}<div><p class="eyebrow">{e(j["company"])}</p><nav class="company-links">{job_company_links}</nav></div></header><h1>{e(j["title"])}</h1><p>{e(j.get("location") or "Location not supplied")} · {e(j.get("employment_type") or "Employment type not supplied")}</p><p>Last observed: {e(j["last_seen"][:10])}. Posting date: {e(j.get("posted_at") or "Not supplied")}.</p><p>{extra_metadata}</p><ul>{evidence_html}</ul>{detail}<a class="apply primary" href="{e(j["url"])}" rel="noopener noreferrer">Open official listing ↗</a> {save_button(j)}{related_html and "<h2>Related roles at this employer</h2><ul>"+related_html+"</ul>"}</article>',True,True,schema)
write("data/indexing-eligible.json",json.dumps({"eligible":eligible_urls,"generated_at":now.isoformat()}))
emit("/settings/","Preferences","Local appearance and data preferences.",'<div class="content" id="preferences"><h1>Settings</h1><p>Preferences stay on this device.</p><label for="pref-theme">Appearance</label><select id="pref-theme"><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select><label for="pref-density">Job card density</label><select id="pref-density"><option value="comfortable">Comfortable</option><option value="compact">Compact</option></select><h2>Search preferences</h2><label for="pref-location">Default location (optional)</label><input id="pref-location" placeholder="City or country" maxlength="120"><label for="pref-sort">Default sort</label><select id="pref-sort"><option value="relevance">Best match</option><option value="new">Newest posted</option><option value="discovery">Newly discovered</option><option value="seen">Recently observed</option><option value="title">Title A–Z</option></select><label class="check"><input type="checkbox" id="pref-motion"> Reduce motion</label><h2>Data and privacy</h2><p>Preferences and applications are stored in this browser. Export a backup in <a href="/tracker/">Tracker</a> before clearing browser data or switching devices.</p><button id="pref-reset-search" type="button" class="secondary">Clear recent searches</button><p id="prefs-status" role="status"></p></div>',False)
emit("/press/","Press and brand kit","Official OpenApplyBot brand assets, media resources and product information.",press_page(full_press),True)
emit("/sponsor/","Sponsor OpenApplyBot","Reach job seekers through clearly labeled sponsorships.",'<div class="content"><h1>Sponsor OpenApplyBot</h1><p>Help sustain free employer-direct discovery. Sponsorship does not change organic ranking.</p><a class="primary" href="mailto:openapplybot@gmail.com">Contact openapplybot@gmail.com ↗</a></div>')
emit("/about/","About","How OpenApplyBot collects and presents job listings. Created by Om Khalane.",'<div class="content"><h1>About OpenApplyBot</h1><p>OpenApplyBot is an independent job-discovery project created by <a href="https://github.com/omkhalane/">Om Khalane (OM KHALANE)</a>. It helps people and AI assistants discover recently observed public employer vacancies and apply through the original employer website.</p><p>Project source: <a href="https://github.com/OpenApplyBot/jobs">github.com/OpenApplyBot/jobs</a>.</p><h2>Corrections and contact</h2><p>Report a listing or propose a source via <a href="https://github.com/OpenApplyBot/jobs/issues">GitHub issues</a>. Do not submit private information there.</p><p>General contact: <a href="mailto:openapplybot@gmail.com">openapplybot@gmail.com</a>. Creator: <a href="mailto:om.khalane.dev@gmail.com">om.khalane.dev@gmail.com</a>.</p><h2>Sponsorship</h2><p>Advertising will be labeled and separate from organic results. No sponsored ranking is enabled.</p></div>')
emit("/privacy/","Privacy","How the static website uses local storage.",'<div class="content"><h1>Privacy</h1><p>Job filters and saved application statuses operate in your browser. No account is required. Saved data stays in local storage; clear site data to remove it. Optional Cloudflare Web Analytics loads only after a visitor opts in when enabled by the operator. Analytics preferences can be changed in the footer. Hosting providers may process ordinary request logs. External employer sites have their own privacy policies. Early-access requests use an email draft; only information you choose to send is received by OpenApplyBot for invitation updates. Contact openapplybot@gmail.com to withdraw your request.</p><p>Public job pages use Google AdSense, which may use cookies and device information to serve and measure ads, subject to applicable consent choices. Company icons may be requested from Google’s favicon service. Private tracker, demo and resume tools do not load ad scripts. Browser storage is not sent to our server; external scripts on public pages execute in the same site origin. Avoid recording sensitive personal information in tracker notes. See <a href="https://policies.google.com/technologies/ads">Google advertising privacy information</a>.</p></div>')
write("404.html",page("Page not found","Return to current job listings.","/404.html",'<div class="content"><h1>Listing unavailable</h1><p>It may have expired or been removed.</p><a href="/jobs/">Browse current listings</a></div>',False))
emit("/explore/","Explore job collections","Browse available job hubs by location, role, skill and employer.",\
     '<div class="content"><h1>Explore job collections</h1><p>Browse indexable collections with real listings.</p><ul>'+''.join(f'<li><a href="{e(p)}">{e(p.strip("/").replace("/"," · ").replace("-"," ").title())}</a></li>' for p in paths if p.startswith(("/jobs/locations/","/jobs/roles/","/jobs/skills/","/jobs/internships/","/jobs/remote/","/jobs/india/","/jobs/entry-level/")) and len(p.split("/"))<6)+'</ul></div>',bool(jobs))
directory_jobs=jobs[:detail_limit]
directory_pages=(len(directory_jobs)+99)//100
directory_links=''.join(f'<a class="secondary" href="/job-directory/{i}/">Page {i}</a>' for i in range(1,directory_pages+1))
emit("/job-directory/","Job directory","Browse generated individual vacancies without JavaScript.",f'<div class="content"><h1>Job directory</h1><p>{len(directory_jobs):,} recently observed vacancies with individual pages. <a href="/jobs/">Search all listings</a>.</p><nav class="quick" aria-label="Job directory pages">{directory_links}</nav></div>',bool(directory_jobs))
for i in range(1,directory_pages+1):
    rows=directory_jobs[(i-1)*100:i*100]
    pagination='<nav class="quick" aria-label="Pagination"><a class="secondary" href="/job-directory/">Directory</a>'+ (f'<a class="secondary" href="/job-directory/{i-1}/">Previous</a>' if i>1 else '')+(f'<a class="secondary" href="/job-directory/{i+1}/">Next</a>' if i<directory_pages else '')+'</nav>'
    emit(f"/job-directory/{i}/",f"Job directory — page {i}",f"Browse observed employer vacancies {((i-1)*100)+1} to {((i-1)*100)+len(rows)}.",f'<div class="content"><h1>Job directory · Page {i}</h1>{pagination}<div class="listing">{cards(rows)}</div>{pagination}</div>',True,True)
# Keep a separate, non-indexable list of temporarily unverified records.
stale_by_id={}
for j in snapshot.get("unverified",[])+snapshot["jobs"]:
    try:
        seen=datetime.fromisoformat(j["last_seen"])
        if cutoff-timedelta(days=27)<=seen<cutoff and not j.get("demo") and not verified_expired(j,verified.get(j["id"]),now):stale_by_id[j["id"]]=j
    except (KeyError,TypeError,ValueError):continue
stale=list(stale_by_id.values())
emit("/unverified/","Temporarily unverified listings","These records have not been observed recently; closure is not established.",'<div class="content"><h1>Temporarily unverified listings</h1><p>These jobs have not been observed in 72 hours. They are not in active results, Google Jobs markup, or the sitemap. Check employer career pages for current availability.</p><p>'+str(len(stale))+' records retained temporarily.</p><ul>'+''.join('<li>'+e(j.get("title"))+' — '+e(j.get("company"))+' · Last seen '+e(j.get("last_seen"))+'</li>' for j in stale[:200])+'</ul></div>',False)
write("ads.txt","google.com, pub-1363188339661193, DIRECT, f08c47fec0942fa0\n")
generate_seo(write,OUT,ORIGIN,paths,jobs,snapshot.get("generated_at"),seo_metadata)
write("_headers",'''/*
  Cache-Control: public, max-age=0, must-revalidate
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=()
  Content-Security-Policy: default-src 'self'; script-src 'self' https://static.cloudflareinsights.com https://pagead2.googlesyndication.com https://*.googlesyndication.com https://*.doubleclick.net https://*.google.com https://*.googleadservices.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://www.google.com https://*.gstatic.com https://*.googlesyndication.com https://*.doubleclick.net https://*.google.com https://*.googleadservices.com; connect-src 'self' https://cloudflareinsights.com https://*.googlesyndication.com https://*.doubleclick.net https://*.google.com https://*.googleadservices.com; frame-src https://*.googlesyndication.com https://*.doubleclick.net https://*.google.com https://*.googleadservices.com; base-uri 'none'; frame-ancestors 'none'; form-action 'self'
/jobs/demo/*
  X-Robots-Tag: noindex, nofollow
/jobs/tracker/*
  X-Robots-Tag: noindex, nofollow
/sign-in/*
  X-Robots-Tag: noindex, nofollow
/data/demo.json
  X-Robots-Tag: noindex, nofollow
/press/downloads/*
  X-Robots-Tag: noindex
/markdown/*
  Content-Type: text/markdown; charset=utf-8
  X-Robots-Tag: noindex
/llms-full.txt
  X-Robots-Tag: noindex
/sitemap.txt
  X-Robots-Tag: noindex
/data/*.json
  X-Robots-Tag: noindex
/immutable/assets/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable
/immutable/data/*
  X-Robots-Tag: noindex
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable
/immutable/social/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable
''')
# Preserve the published UI without rewriting its canonical links.
production = SITE / "production"
for target in ("index.html", "styles/site-v2.css", "setup/index.html",
               "setup/openapplybot.postman_collection.json"):
    source = SITE / "home.html" if target == "index.html" else production / target
    dest = OUT / target
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.unlink(missing_ok=True)  # incremental builds may use hard links
    shutil.copyfile(source, dest)

# Never publish a legacy catalog over the active Pages Functions deployment.
if os.getenv("CF_PAGES_BRANCH") == "main":
    for target in ("jobs/index.html", "jobs/companies/index.html", "jobs/internships/index.html",
                   "robots.txt", "sitemap.xml"):
        if not (OUT / target).is_file() or (OUT / target).read_bytes() != (production / target).read_bytes():
            raise SystemExit(f"Production differs at {target}. Restore the matching catalog and Functions before deploying.")

files=[p for p in OUT.rglob("*") if p.is_file()]
if len(files)>19000 or any(p.stat().st_size>24*1024*1024 for p in files):
    print("Static asset budget exceeded; do not deploy")
    raise SystemExit(42)
build_output.publish()
incremental_cache.finish()
print(f"Incremental cache: {incremental_cache.page_hits} rendered pages reused; {incremental_cache.term_hits} search term hits, {incremental_cache.term_misses} misses.")
print(f"Built {count} listings, {len(files)} files; {len(paths)} indexable pages; reused {build_output.reused}, wrote {build_output.written} generated text files.")
