#!/usr/bin/env python3
"""Import a validated resumed SQLite database into the public snapshot format.

Only jobs linked to an approved manifest source and passing the repository's
public URL/ATS-host validation are exported. Rows older than the freshness
window are excluded. The source database is opened read-only.
"""
import argparse
import json
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "site"))

from scrape_static import MANIFEST, normalize, project, public_url, approved_host, stamp
from snapshot_store import write_snapshot


def parse_seen(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True, help="Resumed SQLite database")
    parser.add_argument("--max-age-hours", type=int, default=72)
    parser.add_argument("--dry-run", action="store_true", help="Validate/count only; write nothing")
    args = parser.parse_args()

    if not args.db.is_file():
        raise SystemExit(f"Database not found: {args.db}")
    if not 1 <= args.max_age_hours <= 720:
        parser.error("--max-age-hours must be between 1 and 720")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    sources = manifest if isinstance(manifest, list) else manifest.get("sources", [])
    approved = {s["slug"]: s for s in sources if isinstance(s, dict) and s.get("slug")}
    now = datetime.now(timezone.utc)
    generated_at = now.isoformat(timespec="seconds")
    cutoff = now - timedelta(hours=args.max_age_hours)

    uri = args.db.resolve().as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True)
    db.row_factory = sqlite3.Row
    integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise SystemExit(f"Database integrity check failed: {integrity}")

    counts = Counter()
    rejected = Counter()
    selected = {}
    query = """
        SELECT j.job_id, j.title, j.company, j.location, j.department,
               j.apply_url, j.posted_at, j.last_seen, j.is_internship,
               j.work_mode, j.employment_type, j.skills_json, j.compensation,
               a.source
        FROM jobs AS j
        JOIN additions AS a ON a.job_id = j.job_id
    """
    for row in db.execute(query):
        counts["joined"] += 1
        source = approved.get(row["source"])
        if not source:
            rejected["source_not_in_manifest"] += 1
            continue
        seen = parse_seen(row["last_seen"])
        if not seen or seen < cutoff:
            rejected["stale_or_invalid_last_seen"] += 1
            continue
        url = public_url(row["apply_url"])
        if not url or not approved_host(url, source):
            rejected["unsafe_or_unapproved_apply_url"] += 1
            continue
        raw = {
            "title": row["title"],
            "url": url,
            "source_job_id": row["job_id"],
            "location": row["location"] or "",
            "department": row["department"] or "",
            "posted_at": row["posted_at"] or "",
            "employment_type": row["employment_type"] or "",
            "compensation_text": row["compensation"] or "",
        }
        item = project(raw, source, generated_at)
        if not item:
            rejected["projection_failed"] += 1
            continue
        item = normalize(item)
        item["last_seen"] = seen.isoformat(timespec="seconds")
        item["first_seen"] = item["last_seen"]
        if row["work_mode"] in ("Remote", "Hybrid", "On-site"):
            item["work_mode"] = row["work_mode"]
        if row["employment_type"]:
            item["employment_type"] = row["employment_type"]
        try:
            skills = json.loads(row["skills_json"] or "[]")
            if isinstance(skills, list):
                item["skills"] = [str(x)[:80] for x in skills if isinstance(x, str)][:80]
        except (TypeError, ValueError):
            pass
        if row["is_internship"]:
            item["employment_type"] = "Internship"
            item["level"] = "Internship"
        key = (item["company_slug"], item["url"])
        previous = selected.get(key)
        if previous is None or item["last_seen"] > previous["last_seen"]:
            selected[key] = item

    db.close()
    rows = sorted(selected.values(), key=lambda x: (x["last_seen"], x["id"]), reverse=True)
    counts["deduplicated_fresh"] = len(rows)

    print("=== RESUMED DATABASE IMPORT VALIDATION ===")
    print("Database integrity:", integrity)
    print("Joined rows:", counts["joined"])
    print("Fresh approved rows after URL validation:", counts["deduplicated_fresh"])
    print("Rejected:", dict(rejected))
    print("Output directory:", ROOT / "data" / "active")
    if args.dry_run:
        print("DRY RUN: no files written.")
        return
    if not rows:
        raise SystemExit("No fresh approved jobs; refusing to replace the active snapshot.")

    from export_collections import generate
    manifest_out = write_snapshot(
        ROOT / "data",
        {"generated_at": generated_at, "jobs": rows, "unverified": []},
    )
    if manifest_out["counts"] != {"jobs": len(rows), "unverified": 0}:
        raise SystemExit("Snapshot count verification failed.")
    generate(ROOT / "data" / "active", iter(rows), generated_at)
    print("Snapshot written:", manifest_out["counts"])
    print("Next: inspect git diff, commit data/active, push the branch, then run the Cloudflare sync workflow.")


if __name__ == "__main__":
    main()
