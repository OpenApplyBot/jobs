"""Read one deployed, content-addressed OpenApplyBot job snapshot."""
import hashlib
import json
import re
from datetime import datetime, timedelta
from urllib.request import Request, urlopen

ORIGIN = "https://openapplybot.pages.dev"
SHARD = re.compile(r"/immutable/data/jobs-[0-9]+\.([0-9a-f]{24})\.json")
MAX_BYTES = 25 * 1024 * 1024


def read_json(path):
    match = SHARD.fullmatch(path)
    if path != "/data/index.json" and not match:
        raise ValueError("Unexpected job feed path")
    request = Request(ORIGIN + path, headers={"User-Agent": "OpenApplyBot/1.0 (+https://openapplybot.pages.dev/)"})
    with urlopen(request, timeout=30) as response:
        content = response.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError("Feed file exceeds the site file limit")
    if match and hashlib.sha256(content).hexdigest()[:24] != match[1]:
        raise ValueError("The downloaded shard does not match the snapshot index")
    return json.loads(content)


def timestamp(value):
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Timestamps must include a UTC offset")
    return parsed


def filters(data):
    limit = data.get("maxResults", 100)
    if type(limit) is not int or not 1 <= limit <= 10000:
        raise ValueError("maxResults must be an integer between 1 and 10000")
    result = {"maxResults": limit}
    for key in ("query", "company", "location"):
        value = data.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"{key} must be text")
        result[key] = value.strip().casefold()
    for key in ("internshipsOnly", "remoteOnly"):
        value = data.get(key, False)
        if not isinstance(value, bool):
            raise ValueError(f"{key} must be a boolean")
        result[key] = value
    since = data.get("firstSeenSince")
    result["since"] = timestamp(since) if since else None
    return result


def select_jobs(rows, criteria, seen, now, allowed_sources):
    for job in rows:
        job_id = job["id"]
        if job_id in seen or job.get("demo"):
            continue
        if allowed_sources is not None and job.get("company_slug") not in allowed_sources:
            continue
        if timestamp(job["last_seen"]) < now - timedelta(days=3):
            continue
        if criteria["remoteOnly"] and job.get("work_mode") != "Remote":
            continue
        if criteria["internshipsOnly"] and job.get("is_internship") is not True:
            continue
        if criteria["query"] not in job["title"].casefold():
            continue
        if criteria["company"] and criteria["company"] != job["company"].casefold():
            continue
        if criteria["location"] not in (job.get("location") or "").casefold():
            continue
        first = job.get("first_seen")
        if criteria["since"] and (not first or timestamp(first) < criteria["since"]):
            continue
        seen.add(job_id)
        yield {
            "id": job_id,
            "title": job["title"],
            "company": job["company"],
            "location": job.get("location") or None,
            "work_mode": job.get("work_mode") or None,
            "employment_type": job.get("employment_type") or None,
            "is_internship": job.get("is_internship"),
            "apply_url": job["url"],
            "first_seen_at": first or None,
            "last_seen_at": job["last_seen"],
        }
