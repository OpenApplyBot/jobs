import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("deploy_preflight",ROOT/"scripts/deploy_preflight.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class DeployPreflightTest(unittest.TestCase):
    def test_budget_and_required_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaisesRegex(ValueError,"Missing build files"):m.inspect(root)
            for name in ("index.html","404.html","_headers","_redirects","robots.txt","sitemap.xml","ads.txt"):
                (root/name).write_text("test")
            (root/"data").mkdir()
            (root/"data/indexnow-manifest.json").write_text(json.dumps({"origin":"https://openapplybot.pages.dev"}))
            self.assertEqual(m.inspect(root)["files"],8)
            (root/"large.bin").write_bytes(b"0"*(m.MAX_BYTES+1))
            with self.assertRaisesRegex(ValueError,"Oversized assets"):m.inspect(root)
