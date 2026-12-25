import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "sync_jobs_to_cloudflare.py"
SPEC = importlib.util.spec_from_file_location("sync_jobs_to_cloudflare", SCRIPT)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


class SyncProjectionTests(unittest.TestCase):
    def setUp(self):
        self.job = {
            "id": "a" * 24,
            "title": "Software Engineer Intern",
            "url": "https://careers.example.com/jobs/123",
            "company": "Example Corp",
            "company_slug": "example",
            "location": "Pune, India",
            "department": "Engineering",
            "employment_type": "Internship",
            "work_mode": "On-site",
            "level": "Internship",
            "skills": ["Python", "C++"],
            "is_internship": True,
            "first_seen": "2026-12-25T10:00:00+00:00",
            "last_seen": "2026-12-25T11:00:00+00:00",
            "posted_at": "2026-12-20",
            "description": "This must never be synchronized.",
            "raw_response": {"secret": "must not be synchronized"},
            "paid": True,
            "off_campus": True,
        }

    def test_projects_only_allowlisted_public_fields(self):
        projected = SYNC.project_job(self.job)
        self.assertIsNotNone(projected)
        self.assertEqual(projected["apply_url"], self.job["url"])
        self.assertEqual(projected["title"], self.job["title"])
        self.assertEqual(projected["metadata"], {"paid": True, "off_campus": True})
        self.assertNotIn("description", projected)
        self.assertNotIn("raw_response", projected)

    def test_rejects_invalid_identifier(self):
        self.job["id"] = "not-a-valid-id"
        self.assertIsNone(SYNC.project_job(self.job))

    def test_rejects_non_https_apply_url(self):
        self.job["url"] = "http://careers.example.com/jobs/123"
        self.assertIsNone(SYNC.project_job(self.job))

    def test_rejects_missing_observation_timestamp(self):
        self.job["last_seen"] = ""
        self.assertIsNone(SYNC.project_job(self.job))


if __name__ == "__main__":
    unittest.main()
