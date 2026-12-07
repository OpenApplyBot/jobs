#!/usr/bin/env python3
"""Synthetic million-record index benchmark; does not contact employers or deploy."""
import argparse
import json
from pathlib import Path
import resource
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"site"))
from shard_search import ShardIndex
from snapshot_store import encode

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--jobs",type=int,default=1_000_000)
    args=parser.parse_args()
    if not 1<=args.jobs<=1_000_000:parser.error("jobs must be 1..1000000")
    start=time.monotonic()
    index=ShardIndex()
    raw_bytes=0
    for offset in range(0,args.jobs,500):
        rows=[]
        for i in range(offset,min(offset+500,args.jobs)):
            row=dict(id=f"{i:024x}",title=("Python Engineer" if i%101==0 else "Software Engineer"),
                     company=f"Employer {i//500%152}",location=("Pune India" if i%2 else "Remote"),
                     location_search=("Pune India" if i%2 else "Remote"),department="Engineering",
                     employment_type="Full-time",work_mode="Remote",level="Entry level",
                     skills=["Python"] if i%101==0 else ["Java"],url=f"https://example.org/jobs/{i}")
            rows.append(row)
        raw_bytes+=len(encode(rows))
        index.add(rows)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        meta=index.publish(root,"jobs")
        files=list(root.rglob("*.json"))
        assert len(index.facets)==(args.jobs+499)//500
        assert len(files)<=64
        assert max((p.stat().st_size for p in files),default=0)<24*1024*1024
        print(json.dumps(dict(records=args.jobs,shards=len(index.facets),sample_metadata_bytes=raw_bytes,
                              index_files=len(files),index_bytes=sum(p.stat().st_size for p in files),
                              seconds=round(time.monotonic()-start,2),
                              peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2))
if __name__=="__main__":
    main()
