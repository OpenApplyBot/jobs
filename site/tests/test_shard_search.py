import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shard_search import ShardIndex,bucket

class ShardSearchTest(unittest.TestCase):
    def test_posting_and_facets(self):
        index=ShardIndex()
        index.add([{"title":"Python engineer","company":"A"}])
        index.add([{"title":"Java developer","company":"B"}])
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            result=index.publish(root,"jobs")
            path=result["buckets"][bucket("pyt")]
            self.assertEqual(json.loads((root/path.lstrip("/")).read_text())["pyt"],[0])
            self.assertEqual(result["facets"][1]["company"],["B"])
            # Cross-field phrases must be indexed just like the worker joins fields.
            path=result["buckets"][bucket("r a")]
            self.assertEqual(json.loads((root/path.lstrip("/")).read_text())["r a"],[0])
