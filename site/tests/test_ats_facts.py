import sys
from pathlib import Path
from datetime import datetime,timezone
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ats_facts import public_facts
from authorized_enrichment import authorized_details
class ATSFactsTest(unittest.TestCase):
    def test_greenhouse_dates(self):
        job={"url":"https://boards.greenhouse.io/example/jobs/1","title":"Python Engineer","department":""}
        x=public_facts({"raw_payload":{"updated_at":"2026-01-01"}},job,"2026-12-01")
        self.assertEqual(x["posted_at"],"")
        self.assertFalse(x["posted_date_verified"])
        x=public_facts({"raw_payload":{"first_published":"2026-01-01"}},job,"2026-12-01")
        self.assertTrue(x["posted_date_verified"])
    def test_lever_salary(self):
        job={"url":"https://jobs.lever.co/example/1","title":"Engineer"}
        x=public_facts({"raw_payload":{"workplaceType":"hybrid","createdAt":1700000000000,"salaryRange":{"min":100000,"max":130000,"currency":"USD","interval":"per-year-salary"}}},job,"2026-12-01")
        self.assertEqual(x["work_mode"],"Hybrid")
        self.assertEqual(x["salary_min"],100000)
        self.assertFalse(x["posted_date_verified"])
    def test_permission_and_description_independent_of_schema(self):
        job={"url":"https://jobs.lever.co/example/1","title":"Engineer","posted_at":""}
        row={"source_job_id":"1","url":job["url"],"raw_payload":{"id":"1","hostedUrl":job["url"],"descriptionPlain":"This role requires at least 3 years of professional experience. A bachelor's degree is expected. Build and maintain reliable systems."}}
        now=datetime.now(timezone.utc)
        self.assertIsNone(authorized_details(row,job,{},now))
        x=authorized_details(row,job,{"redistribution_allowed":True,"permission_reference":"fixture"},now)
        self.assertIn("description",x)
        self.assertNotIn("datePosted",x)
        self.assertIn("experience_text",x)

    def test_source_location_facets(self):
        from discovery_metadata import location_choices
        choices=location_choices({"address":{"addressCountry":"IN","addressRegion":"Maharashtra","addressLocality":"Pune"},"location":"Pune, India"})
        self.assertIn("State / region|Maharashtra",choices)
        self.assertIn("City|Pune",choices)
        self.assertNotIn("State / region|India",choices)
        self.assertEqual(location_choices({}),[])

    def test_structured_job_posting_salary_and_locations(self):
        from discovery_metadata import location_choices
        job={"url":"https://example.org/job/1","title":"Engineer"}
        row={"raw_payload":{"@type":"JobPosting","jobLocation":[{"address":{"addressLocality":"Pune","addressRegion":"Maharashtra","addressCountry":{"name":"India"}}},{"address":{"addressLocality":"Mumbai"}}],"jobLocationType":"TELECOMMUTE","baseSalary":{"currency":"INR","value":{"minValue":1000,"maxValue":2000,"unitText":"MONTH"}}}}
        result=public_facts(row,job,"2026-12-07")
        self.assertIn("City|Mumbai",location_choices(result))
        self.assertIn("Country|India",location_choices(result))
        self.assertEqual(result["salary_period"],"month")
        self.assertEqual(result["work_mode"],"Remote")

    def test_workday_authorized_description(self):
        job={"url":"https://example.wd1.myworkdayjobs.com/jobs/job/Engineer","title":"Engineer","posted_at":""}
        row={"source_job_id":"R1","url":job["url"],"raw_payload":{"jobPostingInfo":{"jobReqId":"R1","title":"Engineer","jobDescription":"<h2>Requirements</h2><p>At least 3 years of professional experience building reliable distributed systems and supporting production services.</p><h2>Benefits</h2><p>Health insurance</p>"}}}
        policy={"redistribution_allowed":True,"permission_reference":"fixture"}
        self.assertIsNone(authorized_details(row,job,{},datetime.now(timezone.utc)))
        result=authorized_details(row,job,policy,datetime.now(timezone.utc))
        self.assertIn("description",result)
        self.assertIn("Health insurance",result["benefits"])
