"""Content-addressed static assets and JSON. Stable URLs are compatibility aliases."""
from hashlib import sha256
import json

def publish(out,kind,name,content):
    digest=sha256(content).hexdigest()[:24]
    stem,ext=name.rsplit(".",1)
    rel=f"immutable/{kind}/{stem}.{digest}.{ext}"
    target=out/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(content)
    return "/"+rel

def assets(source,out):
    mapping={}
    for f in sorted(source.rglob("*")):
        if not f.is_file():continue
        relative=f.relative_to(source).as_posix()
        mapping["/assets/"+relative]=publish(out,"assets",relative,f.read_bytes())
    return mapping

def json_asset(out,name,data,alias=True):
    content=json.dumps(data,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode("utf-8")
    if alias:
        target=out/"data"/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
    return publish(out,"data",name,content)
