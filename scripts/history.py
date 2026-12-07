#!/usr/bin/env python3
"""Archive public metadata to GitHub before installing a new database."""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"site"))
from snapshot_store import snapshot_header, iter_rows, chunks, encode, atomic

def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

def archive(data, snapshot):
    allowed = {"id","company","company_slug","title","location","department","employment_type",
               "url","posted_at","last_seen","first_seen","work_mode","level","skills","compensation",
               "city","country","location_search","is_internship","lifecycle","posted_date_verified"}
    stamp = snapshot.get("generated_at") or datetime.now(timezone.utc).isoformat()
    parsed = datetime.fromisoformat(stamp.replace("Z","+00:00")).astimezone(timezone.utc)
    key = parsed.strftime("%Y-%m-%dT%H%M%SZ") + "-" + hashlib.sha256(stamp.encode()).hexdigest()[:8]
    folder = data/"history"/key
    files = []
    for kind in ("jobs","unverified"):
        rows = ({k:v for k,v in row.items() if k in allowed} for row in snapshot.get(kind, []))
        for i,batch in enumerate(chunks(rows,1024*1024)):
            content = b"".join(encode(row)+b"\n" for row in batch)
            path = folder/f"{kind}-{i:05d}.jsonl"
            atomic(path,content)
            files.append(dict(file=path.name,count=len(batch),bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
    manifest = dict(schema=1, generated_at=stamp, note="Historical observations, not current vacancies.",
                    files=files,count=sum(x["count"] for x in files))
    atomic(folder/"manifest.json",encode(manifest)+b"\n")
    return folder,manifest

def push_archive(folder, manifest):
    if git("branch","--show-current") != "main":
        raise RuntimeError("Archive publication requires main")
    if git("diff","--cached","--name-only"):
        raise RuntimeError("Unrelated staged files: commit or unstage first")
    if git("diff","--name-only"):
        raise RuntimeError("Tracked working-tree changes: commit or stash before archive publication")
    # Conservative local estimate, not an authoritative remote quota.
    sizes=dict(line.split(": ",1) for line in git("count-objects","-v").splitlines() if ": " in line)
    existing=1024*(int(sizes.get("size","0"))+int(sizes.get("size-pack","0")))
    incoming=sum(item["bytes"] for item in manifest["files"])
    if existing+incoming>int(os.environ.get("OPENAPPLY_GIT_BUDGET_BYTES","4000000000")):
        raise RuntimeError("Conservative Git repository budget exceeded; archive retained locally, no database reset")
    rel = folder.relative_to(ROOT)
    group,size = [],0
    def send(paths):
        if not paths:
            return
        git("add","--",*paths)
        if git("diff","--cached","--name-only"):
            git("commit","-m","data: archive jobs "+folder.name,"--",*paths)
        git("push","origin","HEAD:main")
    for item in manifest["files"]:
        if group and size+item["bytes"] > 32*1024*1024:
            send(group)
            group,size = [],0
        content=(folder/item["file"]).read_bytes()
        if hashlib.sha256(content).hexdigest()!=item["sha256"] or content.count(b"\n")!=item["count"]:
            raise RuntimeError("Archive checksum or count mismatch")
        group.append(str(rel/item["file"]))
        size += item["bytes"]
    send(group)
    send([str(rel/"manifest.json")])
    remote = git("ls-remote","origin","refs/heads/main").split()
    if not remote or remote[0] != git("rev-parse","HEAD"):
        raise RuntimeError("Remote archive commit not verified")
    print(f"[OK] GitHub archive verified: {rel} ({manifest['count']:,} records)",flush=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--max-jobs",type=int,default=1_000_000)
    p.add_argument("--max-bytes",type=int,default=2_000_000_000)
    p.add_argument("--force",action="store_true")
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    data=ROOT/"data"
    snapshot=snapshot_header(data)
    if snapshot.get("schema")==2:
        count=sum(snapshot["counts"].values())
        size=sum(x["bytes"] for parts in snapshot["parts"].values() for x in parts)
    else:
        count=sum(len(snapshot.get(k,[])) for k in ("jobs","unverified"))
        size=(data/"jobs.json").stat().st_size
    print(f"[CAPACITY] {count:,}/{args.max_jobs:,} records | {size:,}/{args.max_bytes:,} bytes",flush=True)
    if not count or not (args.force or count>=args.max_jobs or size>=args.max_bytes):
        return
    if not args.check:
        if snapshot.get("schema")==2:
            for kind in ("jobs","unverified"):
                snapshot[kind]=iter_rows(data,snapshot,kind)
        folder,manifest=archive(data,snapshot)
        if manifest["count"]!=count:
            raise RuntimeError("Archive count differs from active snapshot; refusing reset")
        push_archive(folder,manifest)
    raise SystemExit(10)

if __name__=="__main__":
    main()
