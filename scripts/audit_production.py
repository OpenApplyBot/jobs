#!/usr/bin/env python3
"""Live audit of the exact production projection; no DB writes or deployment."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from scrape_static import MANIFEST, DATA, fetch

def latest_failures():
    # Combine full scrape reports and partial audit reports by source, so a
    # successful retry does not erase the status of sources not in that retry.
    folder=Path.home()/".local/share/openapplybot/audit"
    paths=[*(DATA/"reports").glob("*.jsonl"),*(DATA/"active"/"reports").glob("*.jsonl"),*folder.glob("production-*.json")]
    latest={}
    for path in paths:
        try:
            reports=[json.loads(path.read_text())] if path.suffix==".json" else [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
            for report in reports:
                stamp=datetime.fromisoformat(report["finished_at"].replace("Z","+00:00"))
                if stamp.tzinfo is None:stamp=stamp.replace(tzinfo=timezone.utc)
                for row in report["results"]:
                    if row["source"] not in latest or stamp>latest[row["source"]][0]:
                        latest[row["source"]]=(stamp,row["status"])
        except (OSError,ValueError,KeyError,TypeError):
            continue
    if not latest:raise SystemExit("No previous scrape or audit report found")
    return {source for source,(_,status) in latest.items() if status!="ok"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sources")
    p.add_argument("--failed-only",action="store_true")
    p.add_argument("--workers",type=int,choices=range(1,9),default=2)
    p.add_argument("--timeout",type=int,default=180)
    p.add_argument("--retries",type=int,choices=range(0,4),default=1)
    args=p.parse_args()
    if not 10<=args.timeout<=1800:p.error("timeout must be 10–1800 seconds")
    sources=json.loads(MANIFEST.read_text())
    if args.sources:
        wanted=set(args.sources.split(","))
        if not wanted<={s["slug"] for s in sources}:p.error("Unknown source slug")
        sources=[s for s in sources if s["slug"] in wanted]
    if args.failed_only:
        failed=latest_failures()
        sources=[s for s in sources if s["slug"] in failed]
    if not sources:
        print("[OK] No sources selected for audit")
        return
    started=datetime.now(timezone.utc)
    results=[]
    def retry(source):
        for attempt in range(args.retries+1):
            diag={}
            result=fetch(source,args.timeout,diag)
            if result[1] in ("ok","rate_limited"):return (*result,diag)
            if attempt<args.retries:time.sleep(min(30,5*2**attempt))
        return (*result,diag)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(retry,s) for s in sources]):
            source,status,rows,diag=future.result()
            row=dict(source=source["slug"],status=status,count=len({j["id"] for j in rows}),diagnostics=diag)
            results.append(row)
            if status!="ok":print(f"  [DIAG] {row['source']} {json.dumps(diag,separators=(',',':'))}",flush=True)
            print(f"[{len(results):04d}/{len(sources):04d}] {row['source']:<30} {status:<22} {row['count']:>7,} jobs",flush=True)
    report=dict(started_at=started.isoformat(),finished_at=datetime.now(timezone.utc).isoformat(),
                sources=len(sources),successful=sum(r["status"]=="ok" for r in results),results=results)
    folder=Path.home()/".local/share/openapplybot/audit"
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/("production-"+started.strftime("%Y%m%dT%H%M%SZ")+".json")
    target.write_text(json.dumps(report,indent=2)+"\n")
    print(f"[AUDIT] {report['successful']}/{len(sources)} sources passed; {target}")
    if report["successful"]!=len(sources):raise SystemExit(3)

if __name__=="__main__":
    main()
