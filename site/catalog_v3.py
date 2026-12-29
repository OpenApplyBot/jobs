"""Publish the public fields from the desktop v3 snapshot, keeping prior MCP keys stable."""
import hashlib
import json
import lzma
import re
from pathlib import Path
from urllib.parse import urlsplit

from direct_boards import ORIGIN, dump, write_data

SNAPSHOT = "2026-12-29T10:34:05+00:00"
ID_DIGEST = "fb15a10664e975d87fb448da95fe5cb0e3cf253b3b9996c907c826fa90b16575"
PAYLOAD_DIGEST = "4ea13818def72643d759086c581f82e7c152107eaeb3993e33ee73b926ca173b"


def records():
    yield from read_part("inventory-v3.jsonl.xz", "60df794825a61eadcb9c6966148f106ae23f9faacd0a0c1265b1cf91953c908c")
    yield from read_part("catalog-v3.jsonl.xz", PAYLOAD_DIGEST)


def read_part(filename, checksum):
    path = Path(__file__).with_name(filename)
    if hashlib.sha256(path.read_bytes()).hexdigest() != checksum:
        raise ValueError("Unexpected catalog payload")
    with lzma.open(path, "rt", encoding="utf8") as stream:
        for line in stream:
            (key, title, company, location, dept, url, posted, seen, intern, mode,
             employment, skills, pay, basis) = json.loads(line)
            link = urlsplit(url)
            if not (re.fullmatch("[0-9a-f]{24}", key) and title and company and
                    link.scheme == "https" and link.hostname and link.username is None):
                raise ValueError(f"Invalid job {key}")
            yield dict(id=key, title=title, company=company, location=location,
                       department=dept or "", url=url, detail=f"/jobs/{key}/",
                       posted_at=posted, last_seen=seen, is_internship=bool(intern),
                       work_mode=mode, employment_type=employment or "",
                       skills=json.loads(skills or "[]"), compensation=pay or "",
                       date_basis=basis or "")


def append_snapshot(out, data, lookup, urls):
    previous = write_data(out, "index", data)
    # The deployed MCP reader accepts only jobs-<number>.<digest>.json.
    # Keep each original array position so previously issued job keys still work.
    for i, path in enumerate(data["files"]):
        if not re.fullmatch(r"/immutable/data/jobs-[0-9]+[.][a-f0-9]+[.]json", path):
            data["files"][i] = write_data(out, f"jobs-{i}", json.loads((out / path[1:]).read_bytes()))
    initial = data["count"]
    paths, batch = [], []
    employers = set()
    def flush():
        data["files"].append(write_data(out, "jobs-" + str(len(data["files"])), batch))
        data["search"]["facets"].append({"company": sorted({j["company"] for j in batch})})
        batch.clear()

    for job in records():
        key = job["id"]
        if key in lookup or job["url"] in urls:
            raise ValueError(f"Duplicate listing {key}")
        lookup[key] = len(data["files"])
        urls.add(job["url"])
        employers.add(job["company"])
        paths.append(job["detail"])
        batch.append(job)
        if len(batch) == 480:
            flush()
    if batch:
        flush()
    if (len(lookup) != 347432 or len(paths) != 255484 or
            len(data["files"]) != len(data["search"]["facets"]) or
            hashlib.sha256("".join(sorted(lookup)).encode()).hexdigest() != ID_DIGEST):
        raise ValueError("Release does not match the v3 job IDs")
    buckets = [{} for _ in range(256)]
    for key, shard in lookup.items():
        buckets[int(key[:2], 16)][key[2:]] = shard
    for i, bucket in enumerate(buckets):
        (out / f"lookup/{i:02x}.json").write_text(dump(bucket))
    data.update(count=len(lookup), shards=len(data["files"]), generated_at=SNAPSHOT, schema_version=3)
    current = write_data(out, "index", data)
    for name in ("index.html", "jobs/index.html", "jobs/internships/index.html"):
        page = out / name
        markup = page.read_text().replace(previous, current).replace(f"{initial:,}", f"{len(lookup):,}")
        markup = markup.replace("3,412 internships", "6,505 internships")
        if name.startswith("jobs/") and current not in markup:
            raise ValueError(f"Stale search index in {name}")
        page.write_text(markup)
    root = out / "sitemap.xml"
    maps = []
    for i in range(0, len(paths), 25000):
        file = f"sitemap-v3-{i // 25000 + 1}.xml"
        entries = "".join(f"<url><loc>{ORIGIN}{path}</loc></url>\n" for path in paths[i:i+25000])
        (out / file).write_text(f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>')
        maps.append(f"<sitemap><loc>{ORIGIN}/{file}</loc></sitemap>")
    root.write_text(root.read_text().replace("</sitemapindex>", "".join(maps) + "</sitemapindex>"))
    return employers
