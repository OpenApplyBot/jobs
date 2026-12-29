#!/usr/bin/env python3
"""Publish the active, allowlisted OpenApplyBot snapshot to the Cloudflare D1 API.

The script sends only normalized public job metadata. It never uploads raw ATS
responses, job descriptions, credentials, or private scraper diagnostics.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
from snapshot_store import read_snapshot  # noqa: E402

ALLOWED_METADATA = (
    "graduation_batches",
    "paid",
    "off_campus",
    "visa_sponsorship",
    "deadline",
    "eligible_countries",
    "remote_scope",
)


def parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def project_job(row: dict) -> dict | None:
    job_id = row.get("id")
    title = row.get("title")
    apply_url = row.get("url")
    company = row.get("company")
    first_seen = row.get("first_seen")
    last_seen = row.get("last_seen")

    if not isinstance(job_id, str) or not re.fullmatch(r"[a-f0-9]{24}", job_id):
        return None
    if not isinstance(title, str) or not title.strip():
        return None
    if not isinstance(company, str) or not company.strip():
        return None
    if not isinstance(apply_url, str) or not apply_url.startswith("https://"):
        return None
    if not parse_timestamp(first_seen) or not parse_timestamp(last_seen):
        return None

    metadata = {
        key: row[key]
        for key in ALLOWED_METADATA
        if key in row and row[key] is not None
    }

    return {
        "id": job_id,
        "title": title,
        "apply_url": apply_url,
        "company": company,
        "company_slug": row.get("company_slug") or "",
        "location": row.get("location") or "",
        "department": row.get("department") or "",
        "employment_type": row.get("employment_type") or "",
        "work_mode": row.get("work_mode") or "Unknown",
        "experience_level": row.get("level") or "Unknown",
        "skills": row.get("skills") if isinstance(row.get("skills"), list) else [],
        "compensation": row.get("compensation") or "",
        "is_internship": bool(row.get("is_internship")),
        "first_seen": first_seen,
        "last_seen": last_seen,
        "posted_at": row.get("posted_at") or "",
        "metadata": metadata,
    }


def post_json(url: str, token: str, payload: dict, timeout: int) -> dict:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
            # workers.dev runs Browser Integrity Check at Cloudflare's edge.
            # A descriptive UA prevents Python's default urllib UA from being
            # rejected before the request reaches the Worker.
            "User-Agent": "OpenApplyBot-Snapshot-Sync/1.0 (+https://openapplybot.pages.dev/)",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
            if not isinstance(result, dict):
                raise RuntimeError("API returned an unexpected response")
            return result
    except urllib.error.HTTPError as exc:
        # Do not print request bodies, authorization headers, or response bodies.
        raise RuntimeError("Cloudflare API rejected the sync (HTTP %s)." % exc.code) from None
    except urllib.error.URLError:
        raise RuntimeError("Could not reach the OpenApplyBot API.") from None


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync active OpenApplyBot jobs to Cloudflare D1.")
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--dry-run", action="store_true", help="Validate and count without uploading.")
    args = parser.parse_args()

    if not 1 <= args.batch_size <= 50:
        parser.error("--batch-size must be between 1 and 50")
    if not 5 <= args.timeout <= 120:
        parser.error("--timeout must be between 5 and 120 seconds")

    try:
        snapshot = read_snapshot(args.data_dir)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print("Unable to read the active job snapshot: %s" % type(exc).__name__, file=sys.stderr)
        return 1

    now = datetime.now(timezone.utc)
    freshness_cutoff = now - timedelta(hours=72)
    jobs = []
    for row in snapshot.get("jobs", []):
        if not isinstance(row, dict) or row.get("demo"):
            continue
        last_seen = parse_timestamp(row.get("last_seen"))
        if not last_seen or last_seen < freshness_cutoff or last_seen > now + timedelta(minutes=5):
            continue
        projected = project_job(row)
        if projected:
            jobs.append(projected)

    if not jobs:
        print("No valid jobs were found in the active 72-hour snapshot. Nothing was published.", file=sys.stderr)
        return 1

    print("Validated %s active jobs from snapshot %s." % (
        len(jobs), snapshot.get("generated_at") or "unknown"
    ))
    if args.dry_run:
        print("Dry run complete; no network requests were made.")
        return 0

    api_base = os.environ.get("OPENAPPLYBOT_API_URL", "").rstrip("/")
    token = os.environ.get("OPENAPPLYBOT_INGEST_TOKEN", "")
    if not api_base or not token:
        print("Set OPENAPPLYBOT_API_URL and OPENAPPLYBOT_INGEST_TOKEN before syncing.", file=sys.stderr)
        return 2
    if not api_base.startswith("https://"):
        print("OPENAPPLYBOT_API_URL must use HTTPS.", file=sys.stderr)
        return 2

    snapshot_id = uuid.uuid4().hex
    batches = (len(jobs) + args.batch_size - 1) // args.batch_size

    try:
        for index in range(batches):
            chunk = jobs[index * args.batch_size:(index + 1) * args.batch_size]
            result = post_json(
                api_base + "/api/ingest/batch",
                token,
                {"snapshot_id": snapshot_id, "jobs": chunk},
                args.timeout,
            )
            print("Uploaded batch %s/%s (%s jobs)." % (
                index + 1, batches, result.get("accepted", len(chunk))
            ))

        published = post_json(
            api_base + "/api/ingest/complete",
            token,
            {"snapshot_id": snapshot_id},
            args.timeout,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        print("The currently published catalog remains active unless the final publish step succeeded.", file=sys.stderr)
        return 1

    print("Published %s jobs to the active catalog." % published.get("jobs", len(jobs)))
    print("Snapshot: %s" % snapshot_id)
    print("Synced at: %s" % published.get("synced_at", "unknown"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
