"""Bounded, checksummed public snapshot files; read legacy schema 1 too."""
import hashlib
import json
from pathlib import Path

def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(content)
    temp.replace(path)

def chunks(rows, budget=8*1024*1024):
    batch, size = [], 2
    for row in rows:
        raw = encode(row)
        if len(raw) + 2 > budget:
            raise ValueError("Individual record exceeds snapshot budget")
        if batch and size + len(raw) + 1 > budget:
            yield batch
            batch, size = [], 2
        batch.append(row)
        size += len(raw) + 1
    if batch:
        yield batch

def snapshot_header(data):
    data=Path(data)
    manifest=data/"active"/"manifest.json"
    return json.loads((manifest if manifest.exists() else data/"jobs.json").read_text())

def iter_rows(data, snapshot, kind):
    data=Path(data)
    if snapshot.get("schema")!=2:
        yield from snapshot.get(kind,[])
        return
    total=0
    for part in snapshot["parts"][kind]:
        name=part["name"]
        if Path(name).name!=name or not name.endswith(".json"):
            raise ValueError("Invalid snapshot part")
        content=(data/"active"/name).read_bytes()
        if hashlib.sha256(content).hexdigest()!=part["sha256"] or len(content)!=part["bytes"]:
            raise ValueError("Snapshot checksum mismatch: "+name)
        chunk=json.loads(content)
        if len(chunk)!=part["count"]:
            raise ValueError("Snapshot part count mismatch")
        total+=len(chunk)
        yield from chunk
    if total!=snapshot["counts"][kind]:
        raise ValueError("Snapshot total mismatch")

def read_snapshot(data):
    result=snapshot_header(data)
    if result.get("schema")==2:
        for kind in ("jobs","unverified"):
            result[kind]=list(iter_rows(data,result,kind))
    return result

def write_snapshot(data, snapshot):
    data = Path(data)
    parts, counts, keep = {}, {}, set()
    for kind in ("jobs", "unverified"):
        rows = snapshot.get(kind, [])
        counts[kind] = 0
        parts[kind] = []
        for batch in chunks(rows):
            counts[kind] += len(batch)
            content = encode(batch)
            digest = hashlib.sha256(content).hexdigest()
            name = kind + "-" + digest + ".json"
            target = data/"active"/name
            if not target.exists():
                atomic(target, content)
            keep.add(name)
            parts[kind].append(dict(name=name, sha256=digest, count=len(batch), bytes=len(content)))
    manifest = dict(schema=2, generated_at=snapshot.get("generated_at"), parts=parts, counts=counts)
    atomic(data/"active"/"manifest.json", encode(manifest)+b"\n")
    for p in (data/"active").glob("*.json"):
        if p.name not in keep and p.name not in {"manifest.json", "verified-job-details.json"}:
            p.unlink()
    return manifest
