import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from history import archive

class HistoryTest(unittest.TestCase):
    def test_archive_sanitized_and_checksummed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            folder,manifest=archive(root,{"generated_at":"2026-12-01T00:00:00+00:00","jobs":[{"id":"a","title":"Engineer","raw_payload":{"secret":"x"},"description":"private"}],"unverified":[{"id":"b"}]})
            self.assertEqual(manifest["count"],2)
            for part in manifest["files"]:
                raw=(folder/part["file"]).read_bytes()
                self.assertEqual(hashlib.sha256(raw).hexdigest(),part["sha256"])
                for line in raw.splitlines():
                    row=json.loads(line)
                    self.assertNotIn("raw_payload",row)
                    self.assertNotIn("description",row)
