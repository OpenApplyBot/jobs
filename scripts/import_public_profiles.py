"""Join Wikidata SPARQL XML records to a built directory by name + domain or handle.

Supply a directory of records-*.json, the organizations XML and the optional
founding year + headquarters XML. See site/RELEASE.md for the queries.
"""
import collections
import gzip
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

DATA = Path(__file__).resolve().parents[1] / "data"


def normalized(name):
    value = unicodedata.normalize("NFKD", name.casefold()).replace("&", "and")
    value = re.sub(r"(?:\W+(?:inc|corporation|corp|limited|ltd|plc|llc|gmbh|group|ag|se|s\.?a)\.?)+$", "", value)
    return "".join(ch for ch in value if ch.isalnum())


def query_rows(file):
    for _, row in ET.iterparse(file):
        if row.tag.endswith("}result"):
            values = {b.attrib["name"]: b[0].text or "" for b in row if len(b)}
            yield values.pop("item").split("/")[-1], values
            row.clear()


def join(directory, organizations, details=None):
    index = collections.defaultdict(list)
    for path in Path(directory).glob("records-*.json"):
        for slug, record in json.loads(path.read_bytes()).items():
            index[normalized(record["name"])].append((slug, record))
    matches = collections.defaultdict(dict)
    for qid, row in query_rows(organizations):
        key = normalized(row["label"])
        handle = row["id"].strip().strip("/")
        if not re.fullmatch(r"[\w.-]+", handle) or handle in {".", ".."} or not key:
            continue
        try:
            domain = (urlsplit(row["website"]).hostname or "").removeprefix("www.")
        except ValueError:
            continue
        for slug, record in index.get(key, []):
            old = record.get("linkedin", "").rstrip("/").split("/")[-1]
            if not (domain and domain == record.get("domain")) and old.casefold() != handle.casefold():
                continue
            data = matches[slug].setdefault(qid, {"name": record["name"], "wikidata": qid})
            if not old and not handle.isdecimal():
                data.setdefault("linkedin", "https://www.linkedin.com/company/" + handle)
            desc = row.get("description", "")
            if desc and len(desc) < 250 and not record.get("overview") and "disambiguation" not in desc:
                data["description"] = desc
    extras = {}
    if details:
        for qid, item in query_rows(details):
            details_for_item = extras.setdefault(qid, collections.defaultdict(set))
            for field, value in item.items():
                if value:
                    details_for_item[field].add(value)
    output = {}
    for slug, choices in sorted(matches.items()):
        if len(choices) != 1:
            continue
        qid, data = next(iter(choices.items()))
        for field, values in extras.get(qid, {}).items():
            if field == "year" and len(values) == 1 and re.fullmatch(r"[12]\d{3}", min(values)):
                data["founded"] = min(values)
            if field == "hqLabel" and len(values) <= 5:
                data["headquarters"] = " · ".join(sorted(values))
        output[slug] = data
    with gzip.GzipFile(DATA / "public-profiles.json.gz", "wb", mtime=0) as f:
        f.write(json.dumps(output, ensure_ascii=False, separators=(",", ":")).encode())
    print(len(output), "Wikidata matches", collections.Counter(k for d in output.values() for k in d))


if __name__ == "__main__":
    join(*sys.argv[1:])
