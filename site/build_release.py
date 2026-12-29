"""Rebuild the pinned public Pages release without a network connection."""
from direct_boards import append_boards
from company_directory import publish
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
        star = '<a class="github-star" href="https://github.com/OpenApplyBot/jobs" target="_blank" rel="noopener noreferrer" aria-label="Star OpenApplyBot on GitHub"><img src="https://img.shields.io/github/stars/OpenApplyBot/jobs?style=social" alt="Star OpenApplyBot/jobs on GitHub"></a>'
        if 'class="github-star"' not in markup:
            markup = markup.replace('<a class="oab-btn" href="/jobs/">Browse jobs  ↗</a>', star + '<a class="oab-btn" href="/jobs/">Browse jobs  ↗</a>')
            markup = markup.replace('<a class="oab-btn" href="/jobs/">Browse jobs ↗</a>', star + '<a class="oab-btn" href="/jobs/">Browse jobs ↗</a>')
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
    # Build one normalized company record used by static company pages and job pages.
    manifest = json.loads((site.parent / "backend/app/scrapers/manifest.json").read_text())
    overrides_path = site.parent / "data/company-metadata.json"
    overrides = json.loads(overrides_path.read_text()).get("companies", {}) if overrides_path.exists() else {}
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
    company_meta = publish(out, data, companies, manifest, overrides)
    with (out / "styles/site-v2.css").open("a") as css:
        css.write("""
/* Standard company and job identity system */
.github-star{display:inline-flex;align-items:center;justify-content:center;margin-right:10px;vertical-align:middle;flex:0 0 auto}
.github-star img{display:block;width:auto;height:22px;max-width:125px}
.company-directory-item{display:flex!important;align-items:center;gap:12px;min-height:62px}
.company-logo{display:inline-flex;align-items:center;justify-content:center;flex:0 0 auto;width:42px;height:42px;object-fit:contain;border:1px solid #e5e7eb;border-radius:11px;background:#fff;padding:5px}
.company-directory-logo{width:40px;height:40px}
.company-profile-head,.job-company-head{display:flex;align-items:center;gap:16px;margin:16px 0 22px}
.company-profile-logo{width:64px;height:64px}
.company-logo-fallback{font-size:18px;font-weight:750;color:#555;background:#f4f4f5}
.company-profile-head h1,.job-company-head h2{margin:0}
.company-profile-head p{margin:4px 0 0;color:var(--muted,#667085)}
.company-links{display:flex;align-items:center;flex-wrap:wrap;gap:10px;margin:12px 0 20px}
.company-links h2{flex-basis:100%;margin:0}
.company-links a{display:inline-flex;align-items:center;min-height:38px;padding:8px 12px;border:1px solid var(--line,#e5e7eb);border-radius:9px;text-decoration:none}
.company-link-unverified{display:inline-flex;align-items:center;min-height:38px;padding:8px 12px;border:1px dashed var(--line,#e5e7eb);border-radius:9px;color:var(--muted,#667085);font-size:13px}
.job-detail-shell{max-width:900px;margin:32px auto;padding:clamp(18px,4vw,36px);background:var(--paper,#fff);border:1px solid var(--line,#e5e7eb);border-radius:18px;box-shadow:0 8px 30px #1018280a}
.job-detail-shell h1{font-size:clamp(26px,4vw,38px);line-height:1.15;letter-spacing:-.04em;margin:10px 0}
.job-detail-meta{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0}
.job-detail-meta span{padding:6px 10px;border-radius:999px;background:var(--fill,#f3f4f6);font-size:13px}
.job-apply-actions{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:24px 0}
.job-apply-actions .cta{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:0 20px}
@media(max-width:680px){.github-star img{height:20px}.company-profile-head,.job-company-head{align-items:flex-start}.company-profile-logo{width:52px;height:52px}.job-detail-shell{margin:16px 10px;padding:18px}}
""")
    worker = (site / "detail-worker.mjs").read_text()
    worker = worker.replace("/*FILES*/[]", json.dumps(data["files"]))
    worker = worker.replace("/*COMPANIES*/{}", json.dumps(companies))
    worker = worker.replace("/*COMPANY_META*/{}", json.dumps(company_meta))
    worker = apply_footer(out, worker)
    directory = (out / "jobs/companies/index.html").read_text()
    frame = [directory[:directory.index("<title>")],
             directory[directory.index('<link rel="stylesheet"'):directory.index('<main id="directory"')],
             directory[directory.index("</main>"):]]
    profiles = (site / "company-worker.js").read_text().replace("/*FRAME*/[]", json.dumps(frame))
    (out / "_worker.js").write_text(worker + "\n" + profiles)
    (out / "_routes.json").write_text(json.dumps({
        "version": 1, "include": ["/jobs/*"], "exclude": ["/jobs/companies/", "/jobs/internships/*"]}))
    print(f"Validated {len(lookup)} job IDs, {len(data['files'])} shards, {len(companies)} companies")


if __name__ == "__main__":
    build()

