"""Rebuild the pinned public Pages release without a network connection."""
import html
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET

site = Path(__file__).resolve().parent
source = site / "production"
out = site / "dist"


def require(value, message):
    if not value:
        raise ValueError(message)


def asset(url):
    require(url.startswith("/") and ".." not in url and "//" not in url, url)
    path = source / url[1:]
    if path.is_dir():
        path /= "index.html"
    require(path.is_file() and path.stat().st_size, url)
    return path


def links(url):
    origin = "https://openapplybot.pages.dev"
    for node in ET.parse(asset(url)).iter():
        if node.tag.endswith("}loc"):
            require(node.text.startswith(origin + "/"), node.text)
            yield node.text[len(origin):]


def build():
    index = next((source / "immutable/data").glob("index.*.json"))
    require(index.name in asset("/jobs/").read_text(), "Stale search index")
    data = json.loads(index.read_bytes())
    lookup = {f"{n:02x}" + key: value for n in range(256)
              for key, value in json.loads(asset(f"/lookup/{n:02x}.json").read_bytes()).items()}
    seen = set()
    for i, url in enumerate(data["files"]):
        for job in json.loads(asset(url).read_bytes()):
            key = job["id"]
            require(key not in seen and lookup.get(key) == i, key)
            seen.add(key)
            if job.get("favicon_url", "").startswith("/"):
                asset(job["favicon_url"])
    require(len(seen) == len(lookup) == data["count"] == 87555, "Incomplete catalog")
    details = set()
    for sitemap in links("/sitemap.xml"):
        for path in links(sitemap):
            if sitemap == "/sitemap-pages.xml":
                if path != "/":
                    asset(path)
            else:
                details.add(path)
    require(details == {f"/jobs/{key}/" for key in seen}, "Sitemap mismatch")
    companies = {html.unescape(name): slug for slug, name in re.findall(
        r'href="/jobs/companies/([^/]+)/">([^<]+) <small>', asset("/jobs/companies/").read_text())}
    require(companies.get("Salesforce") == "salesforce", "Missing directory")
    worker = (site / "detail-worker.mjs").read_text()
    worker = worker.replace("/*FILES*/[]", json.dumps(data["files"]))
    worker = worker.replace("/*COMPANIES*/{}", json.dumps(companies))
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(source, out)
    shutil.copyfile(site / "home.html", out / "index.html")
    (out / "_worker.js").write_text(worker)
    (out / "_routes.json").write_text(json.dumps({
        "version": 1, "include": ["/jobs/*"], "exclude": ["/jobs/companies/*", "/jobs/internships/*"]}))
    print(f"Validated {len(seen)} job IDs, {len(data['files'])} shards, {len(companies)} companies")


if __name__ == "__main__":
    build()
