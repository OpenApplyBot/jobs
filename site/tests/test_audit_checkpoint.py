import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
import audit_production as audit

class AuditCheckpointTest(unittest.TestCase):
    def test_checkpoint_preserves_pending_and_completed(self):
        with tempfile.TemporaryDirectory() as temp:
            target=Path(temp)/"production-test.json"
            sources=[{"slug":"a"},{"slug":"b"}]
            rows=[{"source":"a","status":"ok","count":12}]
            audit.save_report(target,datetime.now(timezone.utc),sources,rows,"interrupted")
            report=json.loads(target.read_text())
            self.assertEqual(report["pending"],["b"])
            self.assertEqual(report["successful"],1)
            self.assertEqual(report["state"],"interrupted")
            self.assertFalse(target.with_suffix(".tmp").exists())
    def test_partial_audit_overrides_only_finished_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); folder=root/".local/share/openapplybot/audit"
            folder.mkdir(parents=True)
            (root/"reports").mkdir()
            (root/"reports"/"old.jsonl").write_text(json.dumps({"finished_at":"2026-01-01T00:00:00+00:00","results":[{"source":"a","status":"error"},{"source":"b","status":"error"},{"source":"c","status":"error"}]})+"\n")
            (folder/"production-new.json").write_text(json.dumps({"finished_at":"2026-01-02T00:00:00+00:00","results":[{"source":"a","status":"ok"},{"source":"c","status":"rate_limited"}]}))
            with patch.object(audit,"DATA",root), patch.object(Path,"home",return_value=root):
                self.assertEqual(audit.latest_failures(),{"b","c"})
                self.assertEqual(audit.latest_statuses()["c"],"rate_limited")
    def test_cancelled_fetch_does_not_start_process(self):
        stop=threading.Event(); stop.set()
        source={"slug":"x","official_domain":"example.org"}
        self.assertEqual(audit.fetch(source,10,{},stop_event=stop)[1],"cancelled")
