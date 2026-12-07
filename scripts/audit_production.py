#!/usr/bin/env python3
"""Live audit of the exact production projection; no DB writes or deployment."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import os
from scrape_static import MANIFEST, DATA, fetch

def latest_statuses():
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
    return {source:status for source,(_,status) in latest.items()}

def latest_failures():
    return {source for source,status in latest_statuses().items() if status!="ok"}

def save_report(target, started, selected, results, state):
    report=dict(started_at=started.isoformat(),finished_at=datetime.now(timezone.utc).isoformat(),
                state=state,sources=len(selected),completed=len(results),
                successful=sum(r["status"]=="ok" for r in results),
                pending=[s["slug"] for s in selected if s["slug"] not in {r["source"] for r in results}],results=results)
    temp=target.with_suffix(".tmp")
    with temp.open("w",encoding="utf-8") as f:
        json.dump(report,f,indent=2); f.write("\n"); f.flush(); os.fsync(f.fileno())
    temp.replace(target)
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--sources")
    p.add_argument("--failed-only",action="store_true")
    p.add_argument("--skip-rate-limited",action="store_true",help="Exclude sources whose latest result was HTTP 429")
    p.add_argument("--workers",type=int,choices=range(1,9),default=2)
    p.add_argument("--timeout",type=int,default=180)
    p.add_argument("--retries",type=int,choices=range(0,4),default=0)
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
    if args.skip_rate_limited:
        statuses=latest_statuses()
        sources=[s for s in sources if statuses.get(s["slug"])!="rate_limited"]
    if not sources:
        print("[OK] No sources selected for audit")
        return
    started=datetime.now(timezone.utc)
    results=[]
    stop=threading.Event()
    folder=Path.home()/".local/share/openapplybot/audit"
    folder.mkdir(parents=True,exist_ok=True)
    target=folder/("production-"+started.strftime("%Y%m%dT%H%M%S%fZ")+".json")
    save_report(target,started,sources,results,"running")
    print(f"[AUDIT] Checkpoint: {target}",flush=True)
    def retry(source):
        for attempt in range(args.retries+1):
            diag={}
            if stop.is_set():return source,"cancelled",[],diag
            result=fetch(source,args.timeout,diag,stop_event=stop)
            if result[1] in ("ok","rate_limited","cancelled"):return (*result,diag)
            if attempt<args.retries and stop.wait(min(30,5*2**attempt)):
                return source,"cancelled",[],diag
        return (*result,diag)
    def record(future):
        source,status,rows,diag=future.result()
        if status=="cancelled":return
        row=dict(source=source["slug"],status=status,count=len({j["id"] for j in rows}),diagnostics=diag)
        results.append(row)
        save_report(target,started,sources,results,"running")
        if status!="ok":print(f"  [DIAG] {row['source']} {json.dumps(diag,separators=(',',':'))}",flush=True)
        print(f"[{len(results):04d}/{len(sources):04d}] {row['source']:<30} {status:<22} {row['count']:>7,} jobs",flush=True)
    pool=ThreadPoolExecutor(max_workers=args.workers)
    futures={}
    interrupted=False
    try:
        for source in sources:futures[pool.submit(retry,source)]=source
        for future in as_completed(futures):record(future)
    except KeyboardInterrupt:
        interrupted=True
        stop.set()
        for future in futures:future.cancel()
        print("\n[AUDIT] Interrupted; stopping active scrapers and preserving completed results.",flush=True)
    finally:
        stop.set()
        pool.shutdown(wait=True,cancel_futures=True)
        if interrupted:
            done={r["source"] for r in results}
            for future,source in futures.items():
                if source["slug"] not in done and future.done() and not future.cancelled():
                    record(future)
        report=save_report(target,started,sources,results,"interrupted" if interrupted else "complete")
    print(f"[AUDIT] {report['successful']}/{len(sources)} sources passed; {len(results)} completed; {target}")
    if interrupted:raise SystemExit(130)
    if report["successful"]!=len(sources):raise SystemExit(3)

if __name__=="__main__":
    main()
