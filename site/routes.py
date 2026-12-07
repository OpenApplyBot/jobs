"""Canonical job workspace paths. Keep data files and stable individual job IDs unchanged."""
import re
PREFIXES=("internships","off-campus","companies","locations","skills","roles","insights","tools","tracker","settings","alerts","students","explore","job-directory","unverified","demo")
def route(path):
    if path=="/tracker/":return path
    if path=="/data/":return "/jobs/data/"
    if any(path.startswith("/"+p+"/") for p in PREFIXES):return "/jobs"+path
    return path
def links(html):
    return re.sub(r'href="(/[^"]*)"',lambda m:'href="'+route(m.group(1))+'"',html)
def redirects():
    lines=["/radar /jobs/ 301","/radar/ /jobs/ 301","/data /jobs/data/ 301","/data/ /jobs/data/ 301","/signin /sign-in/ 301","/signin/ /sign-in/ 301"]
    for p in PREFIXES:
        if p=="tracker":continue
        lines.extend([f"/{p} /jobs/{p}/ 301",f"/{p}/ /jobs/{p}/ 301",f"/{p}/* /jobs/{p}/:splat 301"])
    return "\n".join(lines)+"\n"
