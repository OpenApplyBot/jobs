import unittest
from datetime import datetime, timezone

from feed import filters, select_jobs


class FeedTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, tzinfo=timezone.utc)
        self.job = {"id": "a", "title": "Software Engineer", "company": "Example", "company_slug": "example",
                    "location": "Pune, India", "work_mode": "Remote", "is_internship": True,
                    "first_seen": "2026-12-01T00:00:00Z", "last_seen": "2026-12-06T00:00:00Z",
                    "url": "https://example.org/jobs/a", "description": "Private field"}

    def select(self, rows, data=None, seen=None, sources=None):
        return list(select_jobs(rows, filters(data or {}), set() if seen is None else seen, self.now, sources))

    def test_query_and_projection(self):
        query = {"query": "engineer", "company": "EXAMPLE", "location": "india", "internshipsOnly": True,
                 "remoteOnly": True, "firstSeenSince": "2026-12-01T01:00:00+01:00"}
        result, = self.select([self.job, self.job], query)
        self.assertEqual(result["apply_url"], self.job["url"])
        self.assertNotIn("description", result)
        self.assertFalse(self.select([self.job], {**query, "company": "Other"}))
        self.assertFalse(self.select([self.job], sources=set()))

    def test_ineligible_rows_and_restart(self):
        old = dict(self.job, last_seen="2026-12-01T00:00:00Z")
        self.assertFalse(self.select([old, dict(self.job, demo=True)]))
        self.assertFalse(self.select([self.job], seen={"a"}))
        self.assertFalse(self.select([dict(self.job, first_seen=None)], {"firstSeenSince": "2026-12-01T00:00:00Z"}))

    def test_invalid_parameters(self):
        for value in ({"maxResults": 0}, {"maxResults": True}, {"remoteOnly": "false"}, {"firstSeenSince": "2026-12-07"}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                filters(value)
