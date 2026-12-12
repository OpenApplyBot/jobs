import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_output import BuildOutput


class IncrementalOutputTests(unittest.TestCase):
    def test_reuse_and_copy_on_write(self):
        with tempfile.TemporaryDirectory() as root:
            site = Path(root)
            dist = site / "dist"
            dist.mkdir()
            old = dist / "index.html"
            old.write_text("unchanged")
            output = BuildOutput(site)
            try:
                output.write_text("index.html","unchanged")
                self.assertEqual(output.reused,1)
                self.assertEqual(old.stat().st_ino,(output.output/"index.html").stat().st_ino)
                output.write_text("index.html","changed")
                self.assertEqual(old.read_text(),"unchanged")
                self.assertEqual((output.output/"index.html").read_text(),"changed")
                self.assertEqual(output.written,1)
                with self.assertRaises(ValueError):
                    output.write_text("../escape","bad")
            finally:
                output.close()
