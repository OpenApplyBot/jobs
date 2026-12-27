"""Add the verified direct-board snapshot to a copy of the pinned release."""
import gzip
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ORIGIN = "https://openapplybot.pages.dev"
NON_JOB = re.compile(r"talent (?:community|pool|pipeline)|future opportunities|general application|"
                     r"expression of interest|register your interest|open application|join our talent", re.I)


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def write_data(out, prefix, value):
    payload = dump(value).encode()
    digest = hashlib.sha256(payload).hexdigest()[:24]
    path = f"immutable/data/{prefix}.{digest}.json"
    (out / path).write_bytes(payload)
    return "/" + path


def company_page(out, template, company, url, jobs):
    name = html.escape(company)
    title = name + " jobs"
    desc = f"Browse {len(jobs)} listings at {name}. Check availability on the employer’s site."
    head = (f'<title>{title} | OpenApplyBot</title><link rel="canonical" href="{ORIGIN}{url}">'
            f'<meta name="description" content="{desc}"><meta property="og:title" content="{title}">'
            f'<meta property="og:description" content="{desc}"><meta property="og:url" content="{ORIGIN}{url}">')
    links = "".join(f'<a class="row" href="{j["detail"]}">{html.escape(j["title"])}'
                    f'<small>{html.escape(j["location"])}</small></a>' for j in jobs)
    page = template[:template.index("<title>")] + head + template[template.index('<link rel="stylesheet"'):]
    page = page[:page.index("<main>")] + f"<main><h1>{title}</h1><p>{desc}</p>{links}" + page[page.index("</main>"):]
    directory = out / url.lstrip("/")
    directory.mkdir()
    (directory / "index.html").write_text(page)


def append_boards(out, data, companies, lookup, existing_urls, old_index):
    payload = json.loads(gzip.decompress(Path(__file__).with_name("direct.json.gz").read_bytes()))
    template = (out / "jobs/companies/salesforce/index.html").read_text()
    directory = out / "jobs/companies/index.html"
    listing = directory.read_text()
    rows = re.findall(r'<a class="row" href="/jobs/companies/[^"]+/">[^<]+ <small>[^<]+</small></a>', listing)
    if len(rows) != len(companies) or "".join(rows) not in listing:
        raise ValueError("Unexpected company directory layout")
    old_rows = "".join(rows)
    initial = len(lookup)
    base_companies = len(companies)
    urls = []
    internships = 0
    for token, board in payload["boards"].items():
        name = board["company"]
        if not re.fullmatch("[a-z0-9-]+", token) or name in companies or token in companies.values():
            raise ValueError(f"Duplicate or unsafe employer: {token}")
        jobs = []
        for external_id, title, location, link, posted in board["jobs"]:
            if not title or NON_JOB.search(title) or link in existing_urls:
                continue
            if urlsplit(link).scheme != "https":
                raise ValueError("Invalid application URL")
            key = hashlib.sha256(f"greenhouse:{token}:{external_id}".encode()).hexdigest()[:24]
            if key in lookup:
                raise ValueError(f"Duplicate job ID: {key}")
            existing_urls.add(link)
            lookup[key] = len(data["files"])
            intern = bool(re.search(r"\bintern(?:ships?|s)?\b", title, re.I))
            internships += int(intern)
            detail = f"/jobs/{key}/"
            jobs.append(dict(id=key, company=name, title=title, location=location, url=link,
                             detail=detail, is_internship=intern, last_seen=payload["observed"],
                             posted_at=posted, date_basis="listing_date" if posted else ""))
            urls.append(detail)
        if not jobs:
            raise ValueError(f"No new jobs: {name}")
        data["files"].append(write_data(out, "jobs-" + token, jobs))
        data["search"]["facets"].append({"company": [name]})
        companies[name] = token
        url = f"/jobs/companies/{token}/"
        urls.append(url)
        company_page(out, template, name, url, jobs)
        rows.append(f'<a class="row" href="{url}">{html.escape(name)} <small>{len(jobs)} listings</small></a>')
    rows.sort(key=lambda row: row.split('">')[1].casefold())
    directory.write_text(listing.replace(old_rows, "".join(rows)))
    buckets = [{} for _ in range(256)]
    for key, number in lookup.items():
        buckets[int(key[:2],16)][key[2:]] = number
    for i, bucket in enumerate(buckets):
        (out / f"lookup/{i:02x}.json").write_text(dump(bucket))
    data.update(count=len(lookup), shards=len(data["files"]))
    index = write_data(out, "index", data)
    for page in ["index.html","jobs/index.html","jobs/internships/index.html","jobs/companies/index.html"]:
        path = out / page
        text = path.read_text().replace(old_index, index)
        text = text.replace(f"{initial:,}", f"{len(lookup):,}").replace("3,346 internships", f"{3346+internships:,} internships")
        text = re.sub(fr"{base_companies}(?= [Ee]mployer names)", str(len(companies)), text)
        path.write_text(text)
    sitemap = out / "sitemap-direct.xml"
    sitemap.write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
                       "".join(f"<url><loc>{ORIGIN}{path}</loc></url>\n" for path in urls) + "</urlset>")
    root = out / "sitemap.xml"
    root.write_text(root.read_text().replace("</sitemapindex>",
        f"<sitemap><loc>{ORIGIN}/{sitemap.name}</loc></sitemap></sitemapindex>"))
    ET.parse(root)
    ET.parse(sitemap)
    if len(data["files"]) != len(data["search"]["facets"]) or len(set(urls)) != len(urls):
        raise ValueError("Inconsistent direct-board data")
    print(f"Added {len(lookup)-initial} jobs, including {internships} internships from {len(companies)-base_companies} employers")
