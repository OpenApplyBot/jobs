import importlib.util
from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("scrape_static", ROOT/"scripts/scrape_static.py")
scrape = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scrape)

class ProjectionTest(unittest.TestCase):
    def setUp(self):
        self.source = dict(slug="example", company_name="Example", official_domain="example.org")
        self.at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self.row = dict(source_job_id="1", title="Software Engineer Intern", url="https://jobs.example.org/jobs/1?utm_source=ignore", raw_payload={"secret":"never"}, description="private raw", visa_sponsorship=True)
    def test_allowlist_and_stable_id(self):
        j = scrape.project(self.row, self.source, self.at)
        self.assertEqual(j["employment_type"], "Internship")
        self.assertEqual(j["url"], "https://jobs.example.org/jobs/1")
        self.assertNotIn("raw_payload", j)
        self.assertNotIn("description", j)
        self.assertNotIn("visa_sponsorship", j)
        self.assertEqual(j["id"], scrape.project(self.row, self.source, self.at)["id"])
    def test_unsafe_url(self):
        for url in ["javascript:alert(1)", "https://user:pass@example.org/jobs/1", "https://example.org/jobs?token=secret", "https://unrelated.test/jobs/1", "https://127.0.0.1/"]:
            self.assertIsNone(scrape.project(dict(self.row,url=url),self.source,self.at))
    def test_employer_specific_alias(self):
        source=dict(self.source,slug="github",official_domain="github.com")
        self.assertTrue(scrape.approved_host("https://www.github.careers/careers-home/jobs/123",source))
        self.assertFalse(scrape.approved_host("https://www.github.careers/careers-home/jobs/123",self.source))
        self.assertFalse(scrape.approved_host("https://github.careers.evil.test/jobs/123",source))
    def test_new_aliases_and_rejection_diagnostics(self):
        for slug,domain in (("lg_electronics","globalcareers.lge.com"),("tiktok","lifeattiktok.com"),("bytedance","joinbytedance.com"),("ltimindtree","careers.ltm.com"),("wells_fargo","www.wellsfargojobs.com"),("coursera","careers.coursera.com")):
            source=dict(self.source,slug=slug)
            self.assertIsNone(scrape.rejection_reason(dict(self.row,url="https://"+domain+"/jobs/1"),source))
            self.assertEqual(scrape.rejection_reason(dict(self.row,url="https://"+domain+"/jobs/1"),self.source),"unapproved_host")
        source=dict(self.source,slug="slice")
        self.assertTrue(scrape.approved_host("https://careers.kula.ai/slice/123-engineer",source))
        self.assertFalse(scrape.approved_host("https://careers.kula.ai/other/jobs/123",source))
        self.assertEqual(scrape.safe_error("requests.exceptions.HTTPError: 403 Client Error for url: https://example.org/?secret=foo"),{"exception":"HTTPError","http_status":403})
    def test_lyft_tenant_only(self):
        source=dict(self.source,slug="lyft")
        self.assertTrue(scrape.approved_host("https://app.careerpuck.com/job-board/lyft/job/123",source))
        self.assertFalse(scrape.approved_host("https://app.careerpuck.com/job-board/other/job/123",source))
        self.assertFalse(scrape.approved_host("https://app.careerpuck.com/job-board/lyft/job/123",self.source))
    def test_explicit_ats(self):
        self.assertIsNotNone(scrape.project(dict(self.row,url="https://jobs.ashbyhq.com/example/123"),self.source,self.at))

class StaticBuildTest(unittest.TestCase):
    def test_fixture_build_and_expiry(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            shutil.copytree(ROOT/"site",root/"site",ignore=shutil.ignore_patterns("dist","__pycache__"))
            (root/"backend/app/scrapers").mkdir(parents=True)
            (root/"data").mkdir()
            manifest=[dict(slug="example",company_name="Example",official_careers_url="https://example.org/careers"), dict(slug="another_company",company_name="Another Company",official_careers_url="https://example.org/careers")]
            (root/"backend/app/scrapers/manifest.json").write_text(json.dumps(manifest))
            now=datetime.now(timezone.utc)
            base=dict(company="Example",company_slug="example",location="Pune",employment_type="Internship",department="",posted_at=now.date().isoformat(),url="https://example.org/job",title="<script>alert(1)</script>")
            rows=[dict(base,id="a"*24,last_seen=now.isoformat()),dict(base,id="b"*24,last_seen=(now-timedelta(days=4)).isoformat()),dict(base,id="c"*24,title="International Payroll Analyst",employment_type="",last_seen=now.isoformat()),dict(base,id="d"*24,title="Database Engine Internals",employment_type="",last_seen=now.isoformat())]
            (root/"data/jobs.json").write_text(json.dumps(dict(schema=1,generated_at=now.isoformat(),jobs=rows)))
            subprocess.run([sys.executable,str(root/"site/build.py")],check=True)
            dist=root/"site/dist"
            self.assertTrue((dist/"jobs"/("a"*24)/"index.html").exists())
            self.assertFalse((dist/"jobs"/("b"*24)/"index.html").exists())
            self.assertIn("&lt;script&gt;",(dist/"jobs/index.html").read_text())
            self.assertNotIn("<script>alert(1)</script>",(dist/"jobs/index.html").read_text())
            self.assertEqual(json.loads((dist/"data/index.json").read_text())["count"],3)
            self.assertTrue((dist/"sitemap.xml").exists())
            from xml.etree import ElementTree as ET
            ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
            index=ET.parse(dist/"sitemap.xml").getroot()
            self.assertTrue(index.tag.endswith("sitemapindex"))
            urls=[]
            for node in index.findall("s:sitemap/s:loc",ns):
                urls.extend(x.text for x in ET.parse(dist/node.text.rsplit("/",1)[-1]).findall("s:url/s:loc",ns))
            self.assertEqual(len(urls),len(set(urls)))
            self.assertFalse(any("/demo/" in u or "/tracker/" in u or "/radar/" in u for u in urls))
            self.assertIn("https://openapplybot.pages.dev/jobs/"+("a"*24)+"/",urls)
            self.assertTrue((dist/"jobs/job-directory/1/index.html").exists())
            self.assertTrue((dist/"llms.txt").exists())
            self.assertTrue((dist/"markdown/collections.md").exists())
            self.assertEqual(set(json.loads((dist/"data/indexnow-manifest.json").read_text())["urls"]),set(urls))
            self.assertTrue((dist/"_headers").exists())
            self.assertTrue((dist/"jobs/companies/example/index.html").exists())
            self.assertTrue((dist/"jobs/companies/another_company/index.html").exists())
            self.assertEqual(len(json.loads((dist/"data/demo.json").read_text())),5)
            self.assertIn("noindex",(dist/"jobs/demo/index.html").read_text())
            self.assertNotIn("/demo/",(dist/"sitemap.xml").read_text())
            self.assertNotIn("demo-", (dist/"feed.xml").read_text())
            self.assertTrue((dist/"jobs/tools/index.html").exists())
            self.assertTrue((dist/"jobs/tracker/index.html").exists())
            self.assertNotIn("/radar/",(dist/"sitemap.xml").read_text())
            internship_page=(dist/"jobs/internships/index.html").read_text()
            self.assertNotIn("International Payroll Analyst",internship_page)
            self.assertNotIn("Database Engine Internals",internship_page)
            self.assertIn('data-scope="internship"',internship_page)
            self.assertEqual(json.loads((dist/"data/internships-index.json").read_text())["count"],1)
            self.assertTrue((dist/"jobs/settings/index.html").exists())
            self.assertTrue((dist/"press/index.html").exists())
            self.assertIn("Press &amp; brand kit",(dist/"jobs/index.html").read_text())
            self.assertIn("compact-footer",(dist/"jobs/index.html").read_text())
            self.assertIn("oab-bottom",(dist/"index.html").read_text())
            self.assertIn("representation-switch",(dist/"index.html").read_text())
            self.assertIn("OM KHALANE",(dist/"index.html").read_text())
            self.assertIn("mobile-nav-toggle",(dist/"jobs/index.html").read_text())
            self.assertIn("suggestions",json.loads((dist/"data/index.json").read_text()))
            self.assertNotIn("www.google.com/s2/favicons?",(dist/"jobs/index.html").read_text())
            self.assertIn("#6246F5",(dist/"assets/logo.svg").read_text())
            self.assertIn("BreadcrumbList",(dist/"jobs"/("a"*24)/"index.html").read_text())
            self.assertIn("pub-1363188339661193",(dist/"ads.txt").read_text())
            self.assertIn("ca-pub-1363188339661193",(dist/"jobs/index.html").read_text())
            self.assertNotRegex((dist/"jobs/demo/index.html").read_text(),r"/immutable/assets/ads\.[a-f0-9]+\.js")
            self.assertNotRegex((dist/"jobs/tracker/index.html").read_text(),r"/immutable/assets/ads\.[a-f0-9]+\.js")
            self.assertEqual(json.loads((dist/"data/indexing-eligible.json").read_text())["eligible"],[])
            self.assertNotIn('"JobPosting"',(dist/"jobs/demo/index.html").read_text())

            import re
            from hashlib import sha256
            homepage=(dist/"jobs/index.html").read_text()
            css_url=re.search(r'href="(/immutable/assets/style\.[a-f0-9]{24}\.css)"',homepage).group(1)
            js_url=re.search(r'src="(/immutable/assets/app\.[a-f0-9]{24}\.js)"',homepage).group(1)
            feed=re.search(r'data-feed="([^"]+)"',homepage).group(1)
            self.assertNotIn('/assets/style.css"',homepage)
            self.assertNotIn('/assets/app.js"',homepage)
            self.assertIn('/immutable/assets/ads.',homepage)
            data=json.loads((dist/feed.lstrip("/")).read_text())
            self.assertEqual(data,json.loads((dist/"data/index.json").read_text()))
            self.assertEqual(sum(len(json.loads((dist/p.lstrip("/")).read_text())) for p in data["files"]),3)
            for url in (css_url,js_url,feed,*data["files"]):
                content=(dist/url.lstrip("/")).read_bytes()
                self.assertIn(sha256(content).hexdigest()[:24],url)
            headers=(dist/"_headers").read_text()
            self.assertIn("Cache-Control: public, max-age=0, must-revalidate",headers)
            self.assertIn("/immutable/assets/*\n  ! Cache-Control\n  Cache-Control: public, max-age=31536000, immutable",headers)
            self.assertNotIn("max-age=3600\n",headers)
            with (root/"site/assets/style.css").open("a") as f:f.write("\n/* regression release */")
            rows[0]["title"]="Updated internship title"
            (root/"data/jobs.json").write_text(json.dumps(dict(schema=1,generated_at=now.isoformat(),jobs=rows)))
            subprocess.run([sys.executable,str(root/"site/build.py")],check=True)
            updated=(dist/"jobs/index.html").read_text()
            self.assertNotIn(css_url,updated)
            self.assertIn(js_url,updated)
            self.assertNotIn(feed,updated)
            new_feed=re.search(r'data-feed="([^"]+)"',updated).group(1)
            self.assertEqual(json.loads((dist/new_feed.lstrip("/")).read_text())["count"],3)



class JobSchemaTest(unittest.TestCase):
    def test_authorized_only(self):
        sys.path.insert(0,str(ROOT/"site"))
        from job_schema import verified_schema, verified_expired
        now=datetime.now(timezone.utc)
        job=dict(id="a"*24,title="Backend Developer",company="Example",posted_at=now.date().isoformat(),url="https://example.org/job")
        details=dict(redistribution_allowed=True,source_url=job["url"],datePosted=job["posted_at"],description="A detailed description supplied and approved by the employer. "*3,address=dict(addressCountry="IN",addressLocality="Pune"))
        self.assertEqual(verified_schema(job,details,now)["@type"],"JobPosting")
        self.assertIsNone(verified_schema(dict(job,demo=True),details,now))
        self.assertIsNone(verified_schema(job,dict(details,redistribution_allowed=False),now))
        self.assertIsNone(verified_schema(job,dict(details,validThrough=(now-timedelta(days=1)).isoformat()),now))
        self.assertTrue(verified_expired(job,dict(details,validThrough=(now-timedelta(days=1)).isoformat()),now))


class InternshipClassificationTest(unittest.TestCase):
    def test_whole_words_and_languages(self):
        sys.path.insert(0,str(ROOT/"site"))
        from job_classification import is_internship
        for title in ("International Payroll Analyst","Senior Software Engineer - Database Engine Internals","Internal Mobility Partner","International Growth Marketing Manager","Internship Program Manager"):
            self.assertFalse(is_internship({"title":title}),title)
        for title in ("Software Engineering Intern","Internship 2026 (International)","Praktikum im internationalen Vertrieb","Data Science Intern (2027 Start)"):
            self.assertTrue(is_internship({"title":title}),title)


class IndexNowRequestTest(unittest.TestCase):
    def test_identifies_client_and_reports_forbidden(self):
        from unittest.mock import patch
        from urllib.error import HTTPError
        from io import BytesIO
        spec=importlib.util.spec_from_file_location("indexnow",ROOT/"scripts/indexnow.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        req=module.site_request(module.ORIGIN+"/data/indexnow-manifest.json")
        self.assertIn("OpenApplyBot-Indexing",req.get_header("User-agent"))
        with patch.object(module,"urlopen",side_effect=HTTPError(req.full_url,403,"Forbidden",{"CF-Ray":"test-ray"},BytesIO(b"Forbidden"))):
            with self.assertRaisesRegex(SystemExit,"HTTP 403.*test-ray.*no URLs submitted"):
                module.fetch(req.full_url)


class GrowthMetadataTest(unittest.TestCase):
    def test_normalization_and_permission(self):
        sys.path.insert(0,str(ROOT/"site"))
        from growth_metadata import normalize,eligible_batch,posted_today
        from authorized_enrichment import authorized_details
        j=normalize({"location":"Remote - Bangalore, India","work_mode":"Unknown"})
        self.assertEqual((j["city"],j["country"],j["work_mode"]),("Bengaluru","India","Remote"))
        self.assertFalse(eligible_batch({"title":"Graduate 2028"},2028))
        self.assertFalse(posted_today({"posted_at":datetime.now(timezone.utc).date().isoformat()},datetime.now(timezone.utc)))
        self.assertIsNone(authorized_details({}, {}, {}, datetime.now(timezone.utc)))
        today=datetime.now(timezone.utc).date().isoformat()
        job={"title":"Engineer","url":"https://example.org/job","posted_at":today}
        raw={"@type":"JobPosting","title":"Engineer","url":job["url"],"datePosted":today,"description":"<p>Employer-approved software development role with detailed tasks and requirements for the successful candidate.</p>","jobLocation":{"address":{"addressCountry":"IN","addressLocality":"Pune"}}}
        self.assertIsNotNone(authorized_details({"raw_payload":raw},job,{"redistribution_allowed":True,"permission_reference":"test permission"},datetime.now(timezone.utc)))
        self.assertIsNone(authorized_details({"raw_payload":raw},job,{"redistribution_allowed":False},datetime.now(timezone.utc)))


class GrowthIndexingAndEmptyTest(unittest.TestCase):
    def test_empty_homepage_stays_real_and_indexable(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            shutil.copytree(ROOT/"site",root/"site",ignore=shutil.ignore_patterns("dist","__pycache__","node_modules"))
            (root/"backend/app/scrapers").mkdir(parents=True)
            (root/"data").mkdir()
            (root/"backend/app/scrapers/manifest.json").write_text("[]")
            (root/"data/jobs.json").write_text('{"jobs":[]}')
            subprocess.run([sys.executable,str(root/"site/build.py")],check=True)
            dist=root/"site/dist";home=(dist/"index.html").read_text()
            self.assertNotIn('content="noindex',home)
            self.assertNotIn('id="results"',home)
            self.assertIn('action="/jobs/"',home)
            self.assertIn('data-demo="0"',(dist/"jobs/index.html").read_text())
            self.assertIn("/internships/* /jobs/internships/:splat 301",(dist/"_redirects").read_text())
            self.assertIn('content="noindex',(dist/"sign-in/index.html").read_text())
            self.assertNotIn("Northstar Studio",home)
            self.assertIn("https://openapplybot.pages.dev/",(dist/"sitemap.txt").read_text().splitlines())
            self.assertTrue((dist/"feeds/internships.xml").exists())
            self.assertTrue((dist/"jobs/tools/resume-checker/index.html").exists())
            self.assertTrue((dist/"jobs/tools/ctc-calculator/index.html").exists())
            self.assertTrue((dist/"jobs/students/index.html").exists())

class ReleaseDiscoveryTest(unittest.TestCase):
    def test_image_sitemap_and_machine_resources_are_publishable(self):
        release_spec=importlib.util.spec_from_file_location("openapply_release",ROOT/"site/build_release.py")
        release=importlib.util.module_from_spec(release_spec)
        release_spec.loader.exec_module(release)
        sitemaps=set(release.links("/sitemap.xml"))
        self.assertIn("/sitemap-images.xml",sitemaps)
        images=set(release.image_links("/sitemap-images.xml"))
        self.assertEqual(images,{
            "/identity/share.jpg",
            "/identity/spiral.png",
            "/identity/icon-512.png",
        })
        for path in images:
            self.assertTrue(release.asset(path).is_file(),path)
        self.assertTrue(release.asset("/about/").is_file())
        self.assertTrue((ROOT/"site/production/llms.txt").is_file())
        self.assertTrue((ROOT/"site/production/llms-full.txt").is_file())

class ProjectDiscoveryDocsTest(unittest.TestCase):
    def test_about_page_matches_shared_inside_design(self):
        page=(ROOT/"site/production/about/index.html").read_text()
        self.assertIn('class="inside guide"',page)
        self.assertIn('class="oab-top"',page)
        self.assertIn('id="setup"',page)
        self.assertIn("@omkhalane (OM KHALANE)",page)
        self.assertIn('href="/llms-full.txt"',page)
        self.assertIn('href="https://github.com/omkhalane/"',page)
        self.assertNotIn("utm_source=",page)

    def test_short_llms_file_links_to_substantially_larger_full_guide(self):
        short=(ROOT/"site/production/llms.txt").read_text()
        full=(ROOT/"site/production/llms-full.txt").read_text()
        self.assertIn("https://openapplybot.pages.dev/llms-full.txt",short)
        self.assertIn("complete machine-readable project guide",short)
        self.assertGreater(len(full),len(short)*5)
        for heading in ("## 1. Project overview","## 4. AI assistant and MCP integration","## 5. REST API","## 6. Understanding job records","## 9. Privacy, security and responsible automation","## 11. Creator, maintainer and contact"):
            self.assertIn(heading,full)
        self.assertIn("@omkhalane (OM KHALANE)",full)
        self.assertIn("openapi.json",full)
