#!/usr/bin/env python3
"""Inspect a Pages build locally before any network upload."""
import argparse
import json
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
MAX_FILES=19000
MAX_BYTES=24*1024*1024
class CapacityExceeded(ValueError):
    pass

def inspect(root):
    if not root.is_dir():raise ValueError("Build directory missing: "+str(root))
    files=[]
    for p in root.rglob("*"):
        if p.is_symlink():raise ValueError("Symlink not allowed in build: "+str(p))
        if p.is_file():files.append((p.relative_to(root).as_posix(),p.stat().st_size))
    names={p for p,_ in files}
    required={"index.html","404.html","_headers","_redirects","robots.txt","sitemap.xml","ads.txt","data/indexnow-manifest.json"}
    missing=required-names
    if missing:raise ValueError("Missing build files: "+", ".join(sorted(missing)))
    if len(files)>MAX_FILES:raise CapacityExceeded(f"Build has {len(files)} files; safe budget {MAX_FILES}")
    oversized=[(p,s) for p,s in files if s>MAX_BYTES]
    if oversized:
        error = CapacityExceeded if all(p.startswith(("data/","immutable/data/")) for p,_ in oversized) else ValueError
        raise error("Oversized assets: "+str(oversized[:10]))
    manifest=json.loads((root/"data/indexnow-manifest.json").read_text())
    if manifest["origin"]!="https://openapplybot.pages.dev":raise ValueError("Build canonical origin is not production")
    return {"files":len(files),"bytes":sum(s for _,s in files),"largest":sorted(files,key=lambda x:x[1],reverse=True)[:10],"by_extension":dict(Counter(Path(p).suffix for p,_ in files)),"social_cards":sum(p.startswith("immutable/social/") for p,_ in files)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--directory",type=Path,default=ROOT/"site/dist")
    args=p.parse_args()
    try:report=inspect(args.directory)
    except CapacityExceeded as exc:
        print(str(exc))
        raise SystemExit(42) from None
    except (ValueError,OSError,KeyError) as exc:raise SystemExit(str(exc)) from None
    print(json.dumps(report,indent=2))
    print("Deployment preflight passed. No upload performed.")
if __name__=="__main__":main()
