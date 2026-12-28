"""Rebuild the pinned public Pages release without a network connection."""
from direct_boards import append_boards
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
    path = (site / "identity" / url[len("/identity/"):]) if url.startswith("/identity/") else (source / url[1:])
    if path.is_dir():
        path /= "index.html"
    require(path.is_file() and path.stat().st_size, url)
    return path


def links(url):
    origin = "https://openapplybot.pages.dev"
    sitemap_loc = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
    for node in ET.parse(asset(url)).iter(sitemap_loc):
        require(node.text.startswith(origin + "/"), node.text)
        yield node.text[len(origin):]


def image_links(url):
    origin = "https://openapplybot.pages.dev"
    image_loc = "{http://www.google.com/schemas/sitemap-image/1.1}loc"
    for node in ET.parse(asset(url)).iter(image_loc):
        require(node.text.startswith(origin + "/"), node.text)
        yield node.text[len(origin):]


def apply_footer(directory, worker):
    footer = (site / "footer.html").read_text().strip()
    # The worker embeds HTML inside a JS template literal.
    require("`" not in footer and "${" not in footer, "Unsafe footer template")
    old = re.compile(r'<div class="oab-bottom" role="contentinfo">.*?</svg></div>', re.S)
    identity = site / "identity"
    shutil.copytree(identity, directory / "identity", ignore=shutil.ignore_patterns("head.html"))
    shutil.copyfile(identity / "favicon.ico", directory / "favicon.ico")
    legacy = directory / "assets/brand/app-icon-violet.png"
    legacy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(identity / "icon-192.png", legacy)
    head = (identity / "head.html").read_text()
    logo = '<img alt="" src="/identity/icon-192.png" width="26" height="26">'

    def brand(markup):
        # Visible repository support link on every static page and generated job page.
        star = '<a class="oab-btn github-star" href="https://github.com/OpenApplyBot/jobs" target="_blank" rel="noopener noreferrer" aria-label="Star OpenApplyBot on GitHub">☆ Star on GitHub ↗</a>'
        if 'class="github-star"' not in markup:
            markup = markup.replace('<a class="oab-btn" href="/jobs/">Browse jobs  ↗</a>', '<a class="oab-btn" href="/jobs/">Browse jobs  ↗</a>' + star)
            markup = markup.replace('<a class="oab-btn" href="/jobs/">Browse jobs ↗</a>', '<a class="oab-btn" href="/jobs/">Browse jobs ↗</a>' + star)
        markup = re.sub(r'<meta [^>]*name="twitter:card"[^>]*>', "", markup)
        markup = markup.replace("</head>", head + "</head>", 1)
        markup = markup.replace("<i></i>OpenApplyBot", logo + "OpenApplyBot")
        markup = markup.replace("/assets/brand/app-icon-violet.png", "/identity/icon-192.png")
        markup = markup.replace('"@type": "Organization", "name": "OpenApplyBot"',
                                '"@type": "Organization", "logo": "https://openapplybot.pages.dev/identity/spiral.png", "name": "OpenApplyBot"')
        return re.sub(r'<svg [^>]*>\s*<rect class="brand-bar brand-bar-1".*?</svg>', logo, markup, flags=re.S)

    for page in directory.rglob("*.html"):
        updated, count = old.subn(lambda _: footer, page.read_text())
        require(count <= 1, f"Unexpected footer count in {page}")
        if count == 0:
            require("</body>" in updated, f"Missing body close in {page}")
            updated = updated.replace("</body>", footer + "</body>", 1)
        page.write_text(brand(updated))
    worker, count = old.subn(lambda _: footer, worker)
    require(count == 1, "Missing job footer")
    shutil.copyfile(site / "footer-v1.js", directory / "footer-v1.js")
    with (directory / "styles/site-v2.css").open("a") as css:
        css.write("\n" + (site / "footer.css").read_text())
    return brand(worker)


def build():
    index = next((source / "immutable/data").glob("index.*.json"))
    require(index.name in asset("/jobs/").read_text(), "Stale search index")
    data = json.loads(index.read_bytes())
    lookup = {f"{n:02x}" + key: value for n in range(256)
              for key, value in json.loads(asset(f"/lookup/{n:02x}.json").read_bytes()).items()}
    seen = set()
    existing_urls = set()
    for i, url in enumerate(data["files"]):
        for job in json.loads(asset(url).read_bytes()):
            key = job["id"]
            require(key not in seen and lookup.get(key) == i, key)
            seen.add(key)
            existing_urls.add(job["url"])
            if job.get("favicon_url", "").startswith("/"):
                asset(job["favicon_url"])
    require(len(seen) == len(lookup) == data["count"] == 87555, "Incomplete catalog")
    asset("/about/")
    details = set()
    for sitemap in links("/sitemap.xml"):
        if sitemap == "/sitemap-images.xml":
            for image_path in image_links(sitemap):
                asset(image_path)
            continue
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
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(source, out)
    shutil.copyfile(site / "home.html", out / "index.html")
    # Enrich the pinned release's pre-rendered employer pages. The release
    # catalogue is intentionally immutable; company links are derived only
    # from the reviewed scraper manifest and optional curated overrides.
    manifest = json.loads((site.parent / "backend/app/scrapers/manifest.json").read_text())
    overrides_path = site.parent / "data/company-metadata.json"
    overrides = json.loads(overrides_path.read_text()).get("companies", {}) if overrides_path.exists() else {}
    for item in manifest:
        slug = item.get("slug", "")
        if not slug:
            continue
        domain = item.get("official_domain", "")
        override = overrides.get(slug, {})
        website = override.get("website", "") or ("https://" + domain if re.fullmatch(r"[A-Za-z0-9.-]+\\.[A-Za-z]{2,}", domain) else "")
        linkedin = override.get("linkedin_company", "")
        def safe_link(value, host=None):
            from urllib.parse import urlsplit
            u = urlsplit(str(value or ""))
            return u.geturl() if u.scheme == "https" and u.hostname and (not host or u.hostname == host or u.hostname.endswith("." + host)) else ""
        website = safe_link(website)
        linkedin = safe_link(linkedin, "linkedin.com")
        page_file = out / "jobs" / "companies" / slug / "index.html"
        if page_file.is_file():
            markup = page_file.read_text()
            links_html = ""
            if website:
                links_html += '<a class="row company-official-link" href="' + html.escape(website, quote=True) + '" rel="noopener noreferrer">Official company website ↗</a>'
            if linkedin:
                links_html += '<a class="row company-linkedin-link" href="' + html.escape(linkedin, quote=True) + '" rel="noopener noreferrer">LinkedIn company page ↗</a>'
            if links_html and "</main>" in markup:
                markup = markup.replace("</main>", '<section class="company-links"><h2>Company links</h2>' + links_html + '</section></main>', 1)
                page_file.write_text(markup)

    # Add the project identity page to the curated HTML sitemap without
    # rewriting the pinned historical company/job catalog.
    pages_sitemap = out / "sitemap-pages.xml"
    pages_tree = ET.parse(pages_sitemap)
    pages_root = pages_tree.getroot()
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    page_locs = {node.text for node in pages_root.findall(ns + "url/" + ns + "loc")}
    about_url = "https://openapplybot.pages.dev/about/"
    if about_url not in page_locs:
        url_node = ET.SubElement(pages_root, ns + "url")
        ET.SubElement(url_node, ns + "loc").text = about_url
        pages_tree.write(pages_sitemap, encoding="utf-8", xml_declaration=True)
    append_boards(out, data, companies, lookup, existing_urls, "/immutable/data/" + index.name)
    worker = (site / "detail-worker.mjs").read_text()
    worker = worker.replace("/*FILES*/[]", json.dumps(data["files"]))
    worker = worker.replace("/*COMPANIES*/{}", json.dumps(companies))
    manifest = json.loads((site.parent / "backend/app/scrapers/manifest.json").read_text())
    overrides_path = site.parent / "data/company-metadata.json"
    overrides = json.loads(overrides_path.read_text()).get("companies", {}) if overrides_path.exists() else {}
    company_meta = {}
    for item in manifest:
        slug = item.get("slug", "")
        if not slug:
            continue
        override = overrides.get(slug, {})
        domain = item.get("official_domain", "")
        website = override.get("website", "") or ("https://" + domain if re.fullmatch(r"[A-Za-z0-9.-]+\\.[A-Za-z]{2,}", domain) else "")
        linkedin = override.get("linkedin_company", "")
        def safe_link(value, host=None):
            from urllib.parse import urlsplit
            u = urlsplit(str(value or ""))
            return u.geturl() if u.scheme == "https" and u.hostname and (not host or u.hostname == host or u.hostname.endswith("." + host)) else ""
        website = safe_link(website)
        linkedin = safe_link(linkedin, "linkedin.com")
        if website or linkedin:
            company_meta[slug] = {"website": website, "linkedin_company": linkedin}
    worker = worker.replace("/*COMPANY_META*/{}", json.dumps(company_meta))
    (out / "_worker.js").write_text(apply_footer(out, worker))
    (out / "_routes.json").write_text(json.dumps({
        "version": 1, "include": ["/jobs/*"], "exclude": ["/jobs/companies/*", "/jobs/internships/*"]}))
    print(f"Validated {len(lookup)} job IDs, {len(data['files'])} shards, {len(companies)} companies")


if __name__ == "__main__":
    build()

