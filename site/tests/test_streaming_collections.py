import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
from export_collections import generate
class StreamingCollectionsTest(unittest.TestCase):
    def test_generator_counts_and_bounded_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            rows=({"title":"Software Engineer","company":"Example","location":"Pune India",
                   "url":f"https://example.org/jobs/{i}","first_seen":f"{i:05d}","level":"Entry level"}
                  for i in range(350))
            generate(root,rows,"fixture")
            result=(root/"collections/india.md").read_text()
            self.assertIn("350 recently observed listings",result)
            self.assertEqual(result.count("[Apply]("),300)
