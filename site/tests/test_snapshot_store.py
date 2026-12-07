import tempfile
import unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from snapshot_store import read_snapshot, write_snapshot, chunks, snapshot_header, iter_rows

class SnapshotStoreTest(unittest.TestCase):
    def test_roundtrip_and_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            rows=[{"id":"a"},{"id":"b"}]
            write_snapshot(root,{"generated_at":"2026-01-01T00:00:00+00:00","jobs":iter(rows),"unverified":iter(())})
            result=read_snapshot(root)
            self.assertEqual(result["jobs"],rows)
            header=snapshot_header(root)
            self.assertNotIn("jobs",header)
            self.assertEqual(list(iter_rows(root,header,"jobs")),rows)
            part=root/"active"/result["parts"]["jobs"][0]["name"]
            part.write_text("[]")
            with self.assertRaises(ValueError):
                read_snapshot(root)
    def test_small_chunks(self):
        rows=[{"id":str(i),"title":"x"*25} for i in range(20)]
        parts=list(chunks(rows,100))
        self.assertEqual([r for part in parts for r in part],rows)
        self.assertGreater(len(parts),1)
