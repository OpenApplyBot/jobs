import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_output import BuildOutput

class BuildOutputTest(unittest.TestCase):
    def test_incomplete_build_preserves_previous(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)
            (site/"dist").mkdir()
            (site/"dist/index.html").write_text("previous")
            build=BuildOutput(site)
            try:
                (build.output/"index.html").write_text("partial")
                with self.assertRaisesRegex(ValueError,"incomplete"):
                    build.publish()
                self.assertEqual((site/"dist/index.html").read_text(),"previous")
            finally:build.close()

    def test_complete_build_replaces_previous(self):
        with tempfile.TemporaryDirectory() as tmp:
            site=Path(tmp)
            (site/"dist").mkdir()
            (site/"dist/index.html").write_text("previous")
            build=BuildOutput(site)
            try:
                for name in ("index.html","404.html","_headers","_redirects","robots.txt","sitemap.xml","data/seo-report.json","data/indexnow-manifest.json"):
                    path=build.output/name
                    path.parent.mkdir(parents=True,exist_ok=True)
                    path.write_text("new")
                build.publish()
                self.assertEqual((site/"dist/index.html").read_text(),"new")
            finally:build.close()
