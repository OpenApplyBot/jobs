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
    paths=sorted([*(DATA/"reports").glob("*.jsonl"),*(DATA/"active"/"reports").glob("*.jsonl")])
    newest=None
    for path in paths:
        for line in path.read_text().splitlines():
            try:
                row=json.loads(line)
                if newest is None or row["finished_at"]>newest["finished_at"]:
                    newest=row
            except (ValueError,KeyError,TypeError):
                pass
    if not newest:raise SystemExit("No previous scrape report found")
    return {r["source"] for r in newest["results"] if r["status"]!="ok"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sources")
    p.add_argument("--failed-only",action="store_true")
    p.add_argument("--workers",type=int,choices=range(1,9),default=4)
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
            result=fetch(source,args.timeout)
            if result[1]=="ok":return result
            if attempt<args.retries:time.sleep(min(15,2**attempt))
        return result
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(retry,s) for s in sources]):
            source,status,rows=future.result()
            row=dict(source=source["slug"],status=status,count=len({j["id"] for j in rows}))
            results.append(row)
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
