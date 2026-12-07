import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts"))
import subprocess
from unittest.mock import patch
import history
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
    def test_verified_remote_and_failed_push(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"work";root.mkdir()
            remote=Path(temp)/"remote.git"
            def git(*args,cwd=root):
                return subprocess.check_output(["git",*args],cwd=cwd,text=True).strip()
            git("init","--bare",str(remote),cwd=Path(temp))
            git("init","-b","main")
            git("config","user.email","fixture@example.org")
            git("config","user.name","Fixture")
            (root/"seed").write_text("seed")
            git("add","seed");git("commit","-m","seed")
            git("remote","add","origin",str(remote));git("push","-u","origin","main")
            folder,manifest=archive(root/"data",{"generated_at":"2026-12-01T00:00:00+00:00","jobs":[{"id":"a"}]})
            with patch.object(history,"ROOT",root):
                history.push_archive(folder,manifest)
                self.assertEqual(git("rev-parse","HEAD"),git("rev-parse","refs/heads/main",cwd=remote))
                git("remote","set-url","origin",str(root/"missing.git"))
                folder,manifest=archive(root/"data",{"generated_at":"2026-12-02T00:00:00+00:00","jobs":[{"id":"b"}]})
                with self.assertRaises(subprocess.CalledProcessError):
                    history.push_archive(folder,manifest)
                self.assertTrue((folder/"manifest.json").is_file())
