"""Cache successful builds for a short freshness interval; never cache failures."""
import hashlib
import os
from pathlib import Path
import subprocess
import time
ROOT=Path(__file__).resolve().parents[1]

def fingerprint():
    h=hashlib.sha256()
    # Time changes freshness classification; do not reuse across 15 minute buckets.
    h.update(str(int(time.time())//900).encode())
    for key in ("SITE_ORIGIN","OPENAPPLY_ANALYTICS_TOKEN","OPENAPPLY_SOCIAL_MODE"):
        h.update((key+"="+os.environ.get(key,"")).encode())
    tracked=subprocess.check_output(["git","ls-files","-z","site","backend/app/scrapers/manifest.json","data","scripts/seo_audit.py","scripts/deploy_preflight.py"],cwd=ROOT).split(b"\0")
    files=[ROOT/os.fsdecode(p) for p in tracked if p and not p.startswith(b"data/history/")]
    files.extend((ROOT/"site/assets/company-icons").glob("*.png"))
    active=ROOT/"data/active"
    if active.exists():
        files.extend([active/"manifest.json",active/"verified-job-details.json"])
        files.extend(sorted((active/"reports").glob("*.jsonl"))[-90:])
    for p in sorted(set(files)):
        h.update(str(p.relative_to(ROOT)).encode())
        if p.is_file():
            with p.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):
                    h.update(block)
    return h.hexdigest()
if __name__=="__main__":
    print(fingerprint())
