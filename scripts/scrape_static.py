#!/usr/bin/env python3
"""Local-only ingestion. Public output is an allowlisted projection, never raw payloads."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import redirect_stdout
from collections import Counter
import tempfile
from datetime import datetime, timezone, timedelta
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import time
import sys
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"site"))
from job_classification import is_internship
from growth_metadata import normalize, split_labeled_title
from authorized_enrichment import authorized_details
from ats_facts import public_facts, skills
from snapshot_store import snapshot_header, iter_rows, write_snapshot
MANIFEST = ROOT / "backend/app/scrapers/manifest.json"
DATA = ROOT / "data"
TTL = timedelta(days=3)
RETENTION = timedelta(days=30)
POLICY = ROOT / "data/source-permissions.json"

def now():
    return datetime.now(timezone.utc)

def stamp():
    return now().isoformat(timespec="seconds")

def atomic(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    temp.replace(path)

def public_url(value):
    if not isinstance(value, str) or len(value) > 2000:
        return None
    try:
        p = urlsplit(value)
        host = p.hostname or ""
        if p.scheme != "https" or "." not in host or p.username or p.password or host.endswith((".local", ".internal")):
            return None
        try:
            ipaddress.ip_address(host)
            return None
        except ValueError:
            pass
        query = []
        for k, v in parse_qsl(p.query, keep_blank_values=True):
            if re.search(r"token|secret|password|session|auth|signature|api.?key|email|credential", k, re.I):
                return None
            if not k.lower().startswith("utm_") and k.lower() not in {"fbclid","gclid"}:
                query.append((k,v))
        return urlunsplit((p.scheme, p.netloc, p.path, urlencode(query), ""))
    except ValueError:
        return None

def clean(value, size=300):
    return re.sub(r"\s+", " ", value).strip()[:size] if isinstance(value, str) else ""

ATS_HOSTS = ("greenhouse.io", "lever.co", "ashbyhq.com", "myworkdayjobs.com", "smartrecruiters.com", "workable.com", "recruitee.com", "teamtailor.com", "icims.com", "jobvite.com", "oraclecloud.com", "successfactors.com", "phenompeople.com", "eightfold.ai", "ultipro.com", "careers-page.com", "jobs.personio.de", "jobs.personio.com", "breezy.hr", "bamboohr.com", "ats.rippling.com")

OFFICIAL_ALIASES = {
    "netflix": ("jobs.netflix.net",), "github": ("github.careers",),
    "waymo": ("careers.withwaymo.com",), "xai": ("spacexsi.com",),
    "lg_electronics": ("globalcareers.lge.com",),
    "tiktok": ("lifeattiktok.com",), "bytedance": ("joinbytedance.com",),
    "slice": ("slice.bank.in",), "ltimindtree": ("careers.ltm.com",),
    "wells_fargo": ("wellsfargojobs.com",), "coursera": ("careers.coursera.com",),
}

def approved_host(url, source):
    host = urlsplit(url).hostname or ""
    official = source["official_domain"].lower().removeprefix("www.")
    if source.get("slug") == "lyft" and host == "app.careerpuck.com":
        return bool(re.fullmatch(r"/job-board/lyft/job/\d+/?",urlsplit(url).path))
    if source.get("slug") == "slice" and host == "careers.kula.ai":
        return bool(re.fullmatch(r"/slice/\d+-[^/]+/?",urlsplit(url).path))
    return any(host == suffix or host.endswith("." + suffix) for suffix in (official, *OFFICIAL_ALIASES.get(source.get("slug"), ()), *ATS_HOSTS))

def project(row, source, at):
    if not isinstance(row, dict):
        return None
    title, url = clean(row.get("title"), 500), public_url(row.get("url"))
    sid = clean(row.get("source_job_id"))
    if not title or not url or not sid or not approved_host(url, source):
        return None
    # No job descriptions, raw responses, emails, inferred visa eligibility, or secrets.
    company = source["company_name"]
    # Keep canonical listing links, not arbitrary application redirects.
    ident = hashlib.sha256((source["slug"] + "\0" + sid).encode()).hexdigest()[:24]
    date = clean(row.get("posted_at"), 100)
    try:
        date = datetime.fromisoformat(date.replace("Z", "+00:00")).date().isoformat()
        if date > at[:10]:
            date = ""
    except ValueError:
        date = ""
    title,location,department=split_labeled_title(title,clean(row.get("location"),500),clean(row.get("department")))
    kind = clean(row.get("employment_type"), 100)
    if is_internship({"title":title,"employment_type":kind}):
        kind = "Internship"
    projected=dict(id=ident, company=company, company_slug=source["slug"], title=title,
                location=location, department=department,
                employment_type=kind, url=url, posted_at=date, last_seen=at, first_seen=at,
                work_mode=next((x for x in ("Remote","Hybrid","On-site") if x.lower() in (clean(row.get("location"))+" "+title).lower()),"Unknown"),
                level="Internship" if kind=="Internship" else "Entry level" if re.search(r"\b(junior|entry.level|graduate|fresher)\b",title,re.I) else "Senior" if re.search(r"\b(senior|staff|principal)\b",title,re.I) else "Unknown",
                skills=[x for x in ("Python","Java","React","TypeScript","SQL","C++","PyTorch","Go","Rust","JavaScript") if re.search(r"(?<![\w])"+re.escape(x)+r"(?![\w])",title+" "+clean(row.get("department")),re.I)], compensation=clean(row.get("compensation_text"),200))
    projected.update(public_facts(row,projected,at))
    return projected

def child(domain):
    sys.path.insert(0, str(ROOT / "backend"))
    # Existing adapters can print diagnostics. Keep stdout exclusively JSON.
    with redirect_stdout(sys.stderr):
        from app.connectors import fetch_jobs
        rows = fetch_jobs("company", domain)
    print(json.dumps(rows, default=str, ensure_ascii=False))

def rejection_reason(row, source):
    if not isinstance(row, dict): return "invalid_row"
    if not clean(row.get("title"), 500): return "missing_title"
    if not clean(row.get("source_job_id")): return "missing_id"
    value = row.get("url")
    url = public_url(value)
    if not url:
        return "unsafe_or_invalid_url"
    if not approved_host(url, source):
        return "unapproved_host"
    return None

def safe_error(stderr):
    # Only exception class and status; never expose request URLs, query strings,
    # headers, raw responses, local paths or exception messages.
    text = stderr.decode("utf-8", "replace") if isinstance(stderr, bytes) else str(stderr)
    classes = re.findall(r"(?m)^(?:[\w.]+\.)?([A-Za-z][A-Za-z0-9]*(?:Error|Exception|Timeout)):", text)
    codes = re.findall(r"\b([45]\d{2})\s+(?:Client Error|Server Error|Too Many Requests|Forbidden|Not Found)", text, re.I)
    if not codes:
        codes=re.findall(r"\b([45]\d{2})\s+error responses",text,re.I)
    return {"exception": classes[-1] if classes else "child_exit", "http_status": int(codes[-1]) if codes else None}

def fetch(source, timeout, diagnostics=None, stop_event=None):
    diag = diagnostics if diagnostics is not None else {}
    diag.clear()
    try:
        with tempfile.TemporaryFile() as errors:
            command=[sys.executable, __file__, "--child", source["official_domain"]]
            if stop_event is None:
                result=subprocess.run(command,stdout=subprocess.PIPE,stderr=errors,timeout=timeout,check=False)
            else:
                if stop_event.is_set():return source,"cancelled",[]
                with subprocess.Popen(command,stdout=subprocess.PIPE,stderr=errors,start_new_session=True) as proc:
                    deadline=time.monotonic()+timeout
                    try:
                        while True:
                            if stop_event.is_set():
                                proc.kill(); proc.communicate()
                                return source,"cancelled",[]
                            remaining=deadline-time.monotonic()
                            if remaining<=0:raise subprocess.TimeoutExpired(command,timeout)
                            try:
                                stdout,_=proc.communicate(timeout=min(.25,remaining))
                                break
                            except subprocess.TimeoutExpired:
                                continue
                    except BaseException:
                        if proc.poll() is None:proc.kill()
                        proc.communicate()
                        raise
                    result=subprocess.CompletedProcess(command,proc.returncode,stdout)
            if result.returncode:
                errors.seek(max(0, errors.tell() - 32768))
                diag.update(safe_error(errors.read(32768)))
                return source, "rate_limited" if diag.get("http_status")==429 else "error", []
        if len(result.stdout) > 80_000_000:
            return source, "oversize", []
        rows = json.loads(result.stdout)
        if not isinstance(rows, list):
            return source, "invalid", []
        at = stamp()
        policy=json.loads(POLICY.read_text()).get(source["slug"],{}) if POLICY.exists() else {}
        valid=[]
        rejected=Counter(); hosts=Counter()
        diag["raw_count"]=len(rows)
        for row in rows:
            reason=rejection_reason(row,source)
            if reason:
                rejected[reason]+=1
                if reason=="unapproved_host":
                    host=urlsplit(public_url(row["url"])).hostname or ""
                    if re.fullmatch(r"[a-z0-9.-]{1,253}",host):hosts[host]+=1
                continue
            x=project(row,source,at)
            if not x:
                rejected["projection_failed"]+=1
                continue
            x=normalize(x)
            details=authorized_details(row,x,policy,now())
            if details:
                x["_authorized_details"]=details
                if details.get("datePosted") and details.get("datePosted")==x.get("posted_at"):x["posted_date_verified"]=True
                x["skills"]=skills(x["title"]+" "+x.get("department","")+" "+details["description"])
                for key in ("graduation_batches","paid","off_campus","visa_sponsorship","deadline","experience_text","education_text"):
                    if key in details:x[key]=details[key]
            valid.append(x)
        diag["rejections"]=dict(rejected)
        diag["rejected_hosts"]=dict(hosts.most_common(10))
        return source, ("ok" if valid else "filtered_unconfirmed" if rows else "empty_unconfirmed"), valid
    except subprocess.TimeoutExpired:
        diag["exception"]="TimeoutExpired"
        return source, "timeout", []
    except (subprocess.CalledProcessError, ValueError, OSError) as exc:
        diag["exception"]=type(exc).__name__
        return source, "error", []

def open_db(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA temp_store=FILE")
    db.execute("CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, last_seen TEXT NOT NULL, payload TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS jobs_seen_idx ON jobs(last_seen)")
    db.execute("CREATE TABLE IF NOT EXISTS discoveries (id TEXT PRIMARY KEY, first_seen TEXT NOT NULL)")
    return db

def collect(args):
    sources = json.loads(MANIFEST.read_text())
    if args.sources:
        wanted = set(args.sources.split(","))
        sources = [s for s in sources if s["slug"] in wanted]
        if {s["slug"] for s in sources} != wanted:
            raise SystemExit("Unknown source slug; inspect manifest.json")
    if not sources:
        raise SystemExit("No sources selected")
    started = stamp()
    results = []
    verified_path=DATA/"active"/"verified-job-details.json"
    seed=verified_path if verified_path.exists() else DATA/"verified-job-details.json"
    verified=json.loads(seed.read_text()) if seed.exists() and not args.fresh else {}
    with open_db(args.db) as db:
        # Recover recent published state if the laptop database is new.
        snapshot = DATA / "jobs.json"
        if snapshot.exists() and not args.fresh and not db.execute("SELECT 1 FROM jobs LIMIT 1").fetchone():
            old_snapshot=snapshot_header(DATA)
            from itertools import chain
            for row in chain(iter_rows(DATA,old_snapshot,"jobs"),iter_rows(DATA,old_snapshot,"unverified")):
                db.execute("INSERT OR IGNORE INTO discoveries VALUES(?,?)",(row["id"],row.get("first_seen") or row["last_seen"]))
                db.execute("INSERT OR IGNORE INTO jobs VALUES(?,?,?)",
                           (row["id"], row["last_seen"], json.dumps(row, ensure_ascii=False)))
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            def retry(source):
                for attempt in range(args.retries + 1):
                    result = fetch(source, args.timeout)
                    if result[1] in ("ok","rate_limited"):
                        return result
                    if attempt < args.retries:
                        time.sleep(min(15, 2 ** attempt))
                return result
            futures=[pool.submit(retry,source) for source in sources]
            for future in as_completed(futures):
                source,status,rows=future.result()
                unique = {r["id"]: r for r in rows}
                for row in unique.values():
                    detail=row.pop("_authorized_details",None)
                    if detail:verified[row["id"]]=detail
                    elif row["id"] in verified and (verified[row["id"]].get("automatic") or verified[row["id"]].get("source_url")!=row["url"]):verified.pop(row["id"],None)
                    db.execute("INSERT OR IGNORE INTO discoveries VALUES(?,?)",(row["id"],row["first_seen"]))
                    row["first_seen"] = db.execute("SELECT first_seen FROM discoveries WHERE id=?",(row["id"],)).fetchone()[0]
                    db.execute("INSERT INTO jobs VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET last_seen=excluded.last_seen,payload=excluded.payload",
                               (row["id"], row["last_seen"], json.dumps(row, ensure_ascii=False)))
                db.commit()
                results.append(dict(source=source["slug"], status=status, count=len(unique)))
                print(f"[{len(results):04d}/{len(sources):04d}] {source['slug']:<30} {status:<18} {len(unique):>7,} jobs", flush=True)
        cutoff = (now()-TTL).isoformat(timespec="seconds")
        db.execute("DELETE FROM jobs WHERE last_seen < ?", ((now()-RETENTION).isoformat(timespec="seconds"),))
        # Keep the large deduplication/sort in SQLite's disk-backed temporary storage.
        db.execute("DROP TABLE IF EXISTS temp.snapshot_ids")
        db.execute("""CREATE TEMP TABLE snapshot_ids AS
            SELECT id,last_seen FROM (
                SELECT id,last_seen,ROW_NUMBER() OVER (
                    PARTITION BY json_extract(payload,'$.company_slug'),json_extract(payload,'$.url')
                    ORDER BY last_seen DESC,id
                ) AS n FROM jobs
            ) WHERE n=1""")
        db.execute("CREATE INDEX temp.snapshot_seen ON snapshot_ids(last_seen,id)")
        published=db.execute("SELECT COUNT(*) FROM snapshot_ids WHERE last_seen>=?",(cutoff,)).fetchone()[0]
        unverified=db.execute("SELECT COUNT(*) FROM snapshot_ids WHERE last_seen<?",(cutoff,)).fetchone()[0]
        finished=stamp()
        report=dict(started_at=started,finished_at=finished,sources=len(sources),
                    successful=sum(x["status"]=="ok" for x in results),published=published,unverified=unverified,results=results)
        report_path=DATA/"active"/"reports"/(started[:10]+".jsonl")
        report_path.parent.mkdir(parents=True,exist_ok=True)
        with report_path.open("a",encoding="utf-8") as f:
            f.write(json.dumps(report,separators=(",",":"))+"\n")
        if args.fresh and report["successful"] < max(1,(len(sources)+1)//2):
            raise SystemExit("Fresh scrape returned valid jobs for fewer than half the sources; previous public snapshot retained.")
        if not report["successful"]:
            raise SystemExit("No source returned valid listings; previous public snapshot retained.")

        def stream(active):
            query="""SELECT j.payload FROM snapshot_ids s JOIN jobs j ON j.id=s.id
                     WHERE s.last_seen """+(">=" if active else "<")+""" ?
                     ORDER BY s.last_seen DESC,s.id"""
            for (payload,) in db.execute(query,(cutoff,)):
                row=normalize(json.loads(payload))
                if not active:
                    row["lifecycle"]="unverified"
                yield row

        # Only the small, authorized enrichment map is retained in Python memory.
        if verified:
            current={}
            for row in stream(True):
                if row["id"] in verified:
                    current[row["id"]]=verified[row["id"]]
            verified=current
        manifest=write_snapshot(DATA,dict(generated_at=finished,jobs=stream(True),unverified=stream(False)))
        if manifest["counts"]!={"jobs":published,"unverified":unverified}:
            raise RuntimeError("Snapshot counts do not match deduplicated SQLite rows")
        atomic(verified_path,verified)
        from export_collections import generate
        generate(DATA/"active",stream(True),finished)
    print(f"Published {published} recent records; report {report_path.relative_to(ROOT)}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--child", help=argparse.SUPPRESS)
    parser.add_argument("--fresh", action="store_true", help="Skip recovery; requires a new empty database")
    parser.add_argument("--retries", type=int, choices=range(0, 4), default=1)
    parser.add_argument("--sources", help="Comma-separated manifest slugs; default all")
    parser.add_argument("--workers", type=int, choices=range(1,9), default=3)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--db", type=Path, default=Path.home()/".local/share/openapplybot/jobs.sqlite3")
    args = parser.parse_args()
    if args.child:
        child(args.child)
    else:
        if not 10 <= args.timeout <= 1800:
            parser.error("timeout must be 10–1800 seconds")
        if args.fresh and args.db.exists():
            parser.error("--fresh requires a new database path")
        collect(args)

if __name__ == "__main__":
    main()
