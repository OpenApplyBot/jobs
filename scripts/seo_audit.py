#!/usr/bin/env python3
"""Offline SEO integrity audit; no external calls."""
from pathlib import Path
import json
from html.parser import HTMLParser
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]/"site/dist"
NS={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
class Head(HTMLParser):
    def __init__(self):
        super().__init__();self.canon=[];self.noindex=False;self.title=False;self.desc=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="link" and a.get("rel")=="canonical":self.canon.append(a.get("href"))
        if tag=="meta" and a.get("name")=="robots" and "noindex" in a.get("content",""):self.noindex=True
        if tag=="meta" and a.get("name")=="description" and a.get("content"):self.desc=True
        if tag=="title":self.title=True
def main():
    report=json.loads((ROOT/"data/seo-report.json").read_text())
    manifest=json.loads((ROOT/"data/indexnow-manifest.json").read_text())
    origin=manifest["origin"]
    index=ET.parse(ROOT/"sitemap.xml").getroot()
    assert index.tag.endswith("sitemapindex")
    seen=set()
    for child in index.findall("s:sitemap/s:loc",NS):
        u=urlsplit(child.text);assert child.text.startswith(origin+"/") and "/" not in u.path[1:]
        entries=ET.parse(ROOT/u.path[1:]).findall("s:url/s:loc",NS)
        assert len(entries)<=5000
        for loc in entries:
            url=loc.text;assert url.startswith(origin+"/") and url not in seen,url
            path=urlsplit(url).path
            assert not path.startswith(("/jobs/demo/","/jobs/tracker/","/radar/","/sign-in/")),url
            file=ROOT/path.lstrip("/")/"index.html"
            h=Head();h.feed(file.read_text())
            assert h.canon==[url] and not h.noindex and h.title and h.desc,url
            seen.add(url)
    assert seen==set(manifest["urls"])==set((ROOT/"sitemap.txt").read_text().splitlines())
    assert len(seen)==report["indexable_urls"]
    assert "Sitemap: "+origin+"/sitemap.xml" in (ROOT/"robots.txt").read_text()
    for p in ["llms.txt","llms-full.txt","markdown/overview.md","markdown/collections.md","ads.txt"]:
        assert (ROOT/p).exists(),p
    for p in ["jobs/demo/index.html","jobs/tracker/index.html","sign-in/index.html"]:
        h=Head();h.feed((ROOT/p).read_text());assert h.noindex,p
    print(json.dumps(report,indent=2))
    print("SEO audit passed: canonical, unique, indexable sitemap URLs and private-page exclusions.")
if __name__=="__main__":
    try:main()
    except (OSError,ValueError,KeyError) as exc:raise SystemExit("SEO audit failed: "+str(exc)+"; run a successful site/build.py first.") from None
