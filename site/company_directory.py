"""Publish company records independently of the pinned job index."""
import csv
import gzip
import hashlib
import html
import json
import re
import shutil
import unicodedata
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, urlsplit

from direct_boards import ORIGIN, dump, write_data

SITE = Path(__file__).resolve().parent
DATA = SITE.parent / "data"
BASE = "/jobs/companies/"
ICON_BASE = "https://www.google.com/s2/favicons?sz=128&domain="
DEFAULT_ICON = "/identity/icon-192.png"


def icon_url(record):
    domain = record.get("domain")
    return ICON_BASE + quote(domain) if domain else DEFAULT_ICON


FEATURED = "Google|Microsoft|Amazon|Apple|NVIDIA|Meta|OpenAI|Tata Consultancy Services|Infosys|Tesla|Accenture|TraceLink".split("|")


def key(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def safe(value, linkedin=False):
    try:
        u = urlsplit(value or "")
        if u.scheme == "https" and u.hostname and not u.username and not u.password:
            if not linkedin or (u.hostname in ("linkedin.com", "www.linkedin.com") and u.path.startswith("/company/")):
                return value
    except ValueError:
        pass
    return ""


def catalog(companies, manifest, overrides, employers=()):
    records = {}
    by_name = {}
    by_domain = {}

    def add(name, domain="", careers="", slug=None):
        ident = key(name)
        if ident not in by_name:
            if not slug:
                ascii_name = unicodedata.normalize("NFKD", ident).encode("ascii", "ignore").decode()
                slug = re.sub("[^a-z0-9]+", "-", ascii_name)[:90].strip("-")
                if not slug or slug in records:
                    slug = (slug or "org") + "-" + hashlib.sha256(ident.encode()).hexdigest()[:12]
            if slug in records:
                raise ValueError(f"Duplicate company slug {slug}")
            by_name[ident] = slug
            records[slug] = {"name": name}
        result = records[by_name[ident]]
        if domain and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", domain.lower()):
            result.setdefault("domain", domain.lower())
            by_domain.setdefault(domain.lower(), result)
        if safe(careers):
            result.setdefault("careers", careers)
        return result

    for name, slug in companies.items():
        add(name, slug=slug)
    with (DATA / "employers.csv").open(encoding="utf8") as stream:
        for item in csv.DictReader(stream):
            r = add(item["name"], item["domain"], item["careers"])
            if item["historical_listings"]:
                r["past"] = int(item["historical_listings"])
    for m in manifest:
        add(m["company_name"], m.get("official_domain"), m.get("official_careers_url"))
    with gzip.open(DATA / "companies.csv.gz", "rt", encoding="utf8") as stream:
        for item in csv.DictReader(stream):
            name, domain = item.pop("name"), item.pop("domain")
            r = by_domain.get(domain)
            if r and key(r["name"]) != key(name):
                continue
            r = add(name, domain)
            if r.get("domain") != domain:
                continue
            r["linkedin"] = safe("https://www.linkedin.com/" + item.pop("handle"), True)
            r.update({k: v for k, v in item.items() if v})
            r["snapshot"] = True
    enriched = json.loads((DATA / "company-highlights.json").read_text())
    for name, fields in enriched.items():
        add(name).update(fields)
    # Legacy job-board labels often differ from their parent company names.
    with (DATA / "employer-matches.csv").open(encoding="utf8") as stream:
        for match in csv.DictReader(stream):
            r = records.get(by_name.get(key(match["employer"])))
            if r and r.get("domain", "") != match["domain"]:
                continue
            if not r or r["name"] != match["employer"] or r.get("linkedin"):
                continue
            if not match["domain"] and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", match["website"]):
                r["domain"] = match["website"]
            r["linkedin"] = safe("https://www.linkedin.com/" + quote(match["handle"], safe="/"), True)
            r["snapshot"] = True
            for field in ("industry", "size", "type", "founded", "city", "state", "country"):
                if match[field]:
                    r.setdefault(field, match[field])
    with gzip.open(DATA / "public-profiles.json.gz", "rt", encoding="utf8") as stream:
        for slug, extra in json.load(stream).items():
            r = records.get(slug)
            if not r or r["name"] != extra["name"]:
                continue
            for field in ("founded", "headquarters", "wikidata", "description"):
                if extra.get(field):
                    r.setdefault(field, extra[field])
            if not r.get("linkedin"):
                r["linkedin"] = safe(extra.get("linkedin"), True)
    # Resolve aliases against the existing directory before allocating new slugs.
    for name in sorted(employers):
        add(name)
        companies[name] = by_name[key(name)]
    for slug, r in records.items():
        override = overrides.get(slug, {})
        r["website"] = safe(override.get("website")) or safe("https://" + r["domain"] if r.get("domain") else "")
        if r["website"]:
            r["domain"] = urlsplit(r["website"]).hostname
        r["linkedin"] = safe(override.get("linkedin_company"), True) or r.get("linkedin", "")
    return records, by_name


def publish(out, data, companies, manifest, overrides, employers=()):
    pinned = set(companies.values())
    records, names = catalog(companies, manifest, overrides, employers)
    target = out / "directory"
    target.mkdir()
    by_company = defaultdict(list)
    for path in data["files"]:
        for job in json.loads((out / path[1:]).read_bytes()):
            slug = companies[job["company"]]
            by_company[slug].append([job["id"], job["title"], job.get("location") or "",
                                     job.get("posted_at") or "", job.get("work_mode") or ""])
    listings = target / "jobs"
    listings.mkdir()
    for slug, jobs in by_company.items():
        jobs.sort(key=lambda j: j[3], reverse=True)
        records[slug]["count"] = len(jobs)
        for offset in range(0, len(jobs), 160):
            (listings / f"{slug}-{offset // 160 + 1}.json").write_text(dump(jobs[offset:offset+160]))
    buckets = defaultdict(dict)
    for slug, record in records.items():
        # Same ASCII hash as company-worker.js. One asset lookup per profile.
        value = 0
        for ch in slug:
            value = (value * 31 + ord(ch)) % 1024
        buckets[value][slug] = record
    for i, bucket in buckets.items():
        (target / f"records-{i}.json").write_text(dump(bucket))
    for file in ("directory.js", "company.css", "profile.js", "company-icons.js", "job-detail.js", "job-detail.css"):
        shutil.copyfile(SITE / file, target / file)
    ordered = sorted(records, key=lambda s: key(records[s]["name"]))
    featured = [names[key(name)] for name in FEATURED if key(name) in names]
    rows = [[s, records[s]["name"], records[s].get("count", 0), records[s].get("country", ""), records[s].get("domain", "")]
            for s in ordered]
    search = write_data(out, "directory", rows)
    total = len(records)
    directory = out / "jobs/companies/index.html"
    template = directory.read_text()
    title = "Company directory | OpenApplyBot"
    desc = f"Explore {total:,} company profiles, including employers without current job listings."
    prefix = template[:template.index("<title>")]
    shell = template[template.index('<link rel="stylesheet"'):template.index("<main>")]
    shell = shell.replace("</head>", '<link rel="stylesheet" href="/directory/company.css"><script defer src="/directory/company-icons.js"></script></head>')
    end = template[template.index("</main>"):]
    initial = "".join(
        f'<a class="org" href="{BASE}{s}/"><img class="tile" alt="" width="44" height="44" '
        f'loading="lazy" decoding="async" referrerpolicy="no-referrer" src="{DEFAULT_ICON}" '
        f'data-company-icon="{html.escape(icon_url(records[s]))}">'
        f'<span>{html.escape(records[s]["name"])}<small>{records[s].get("count", 0):,} indexed jobs</small></span></a>'
        for s in featured)
    directory.write_text(f'''{prefix}<title>{title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{ORIGIN}{BASE}"><meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">{shell}
<main id="directory" data-index="{search}" data-icon-base="{html.escape(ICON_BASE)}" data-default-icon="{DEFAULT_ICON}">
<h1>Company directory</h1><p>Explore {total:,} profiles · {len(by_company):,} companies with indexed jobs</p>
<div class="find"><input type="search" id="orgsearch" aria-label="Find a company" placeholder="Search by company name" autocomplete="off">
<select id="region" aria-label="Country"><option value="">All countries</option></select>
<label><input type="checkbox" id="hiring"> With jobs</label></div>
<nav id="letters" aria-label="First letter"></nav>
<section id="featured"><h2>Featured companies</h2><div class="orgs">{initial}</div></section>
<h2 id="matches" tabindex="-1" aria-live="polite">All companies</h2>
<div class="orgs" id="results"></div><nav id="pager" aria-label="Company pages"></nav>
<noscript>Enable JavaScript to search the full directory.</noscript>
<script defer src="/directory/directory.js"></script>{end}''')
    home = out / "index.html"
    markup = re.sub(r"[\d,]+ employer names in the catalog\.",
                    f'<a href="{BASE}">{total:,} company profiles in the directory →</a>', home.read_text())
    markup = re.sub(r'>[\d,]+</span>(\s*<span [^>]*>)Employer names</span>',
                    lambda m: f'>{total:,}</span>{m[1]}Company profiles</span>', markup)
    home.write_text(markup)
    # Current employers already appear in the pinned and direct sitemaps.
    extra = [s for s in ordered if s not in pinned]
    maps = []
    for offset in range(0, len(extra), 25000):
        file = f"sitemap-companies-{offset // 25000 + 1}.xml"
        entries = "".join(f"<url><loc>{ORIGIN}{BASE}{s}/</loc></url>\n" for s in extra[offset:offset+25000])
        (out / file).write_text(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>')
        maps.append(f"<sitemap><loc>{ORIGIN}/{file}</loc></sitemap>")
    root = out / "sitemap.xml"
    root.write_text(root.read_text().replace("</sitemapindex>", "".join(maps) + "</sitemapindex>"))
    print(f"Published {total:,} profiles, {sum(bool(r['linkedin']) for r in records.values()):,} LinkedIn links")
    return {s: {"website": records[s]["website"], "linkedin_company": records[s]["linkedin"],
                "logo": icon_url(records[s]), "industry": records[s].get("industry", ""),
                "overview": records[s].get("overview") or records[s].get("description", ""),
                "count": records[s].get("count", 0)} for s in companies.values()}

