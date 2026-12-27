from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from agent_memory_framework.cli import main
from agent_memory_framework.store import SQLiteMemory


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.src = SQLiteMemory(Path(self.tmp.name)/"source.db", clock=lambda: self.now)
        self.dst = SQLiteMemory(Path(self.tmp.name)/"dest.db", clock=lambda: self.now, max_records=2)

    def exported(self):
        return [asdict(r) for r in self.src.export("sample")]

    def test_roundtrip_idempotent_and_preserves_ttl(self):
        record = self.src.add("sample", "fixture", source_ref="source", ttl_seconds=60)
        rows = self.exported()
        self.assertEqual(self.dst.restore("sample", rows), {"inserted":1,"unchanged":0,"expired":0})
        self.assertEqual(self.dst.export("sample"), (record,))
        self.assertEqual(self.dst.restore("sample", rows)["unchanged"], 1)
        self.now += timedelta(seconds=61)
        self.assertEqual(self.dst.export("sample"), ())
        self.assertEqual(self.dst.restore("sample", rows)["expired"], 1)
        self.assertEqual(self.dst.export("sample"), ())

    def test_wrong_scope_rejected(self):
        self.src.add("sample", "fixture")
        with self.assertRaises(ValueError):
            self.dst.restore("other", self.exported())
        self.assertEqual(self.dst.export("other"), ())

    def test_conflict_rolls_back_entire_batch(self):
        r = self.src.add("sample", "first")
        self.dst.restore("sample", self.exported())
        second = self.src.add("sample", "second")
        rows = [asdict(second), dict(asdict(r), text="changed")]
        with self.assertRaises(ValueError):
            self.dst.restore("sample", rows)
        self.assertEqual(self.dst.export("sample"), (r,))

    def test_id_conflict_across_namespaces_does_not_overwrite(self):
        other = self.dst.add("other", "protected fixture")
        r = asdict(self.src.add("sample", "fixture"))
        r["id"] = other.id
        with self.assertRaises(ValueError):
            self.dst.restore("sample", [r])
        self.assertEqual(self.dst.export("sample"), ())
        self.assertEqual(self.dst.export("other"), (other,))

    def test_capacity_rolls_back(self):
        for i in range(3):
            self.src.add("sample", f"fixture {i}")
        with self.assertRaises(ValueError):
            self.dst.restore("sample", self.exported())
        self.assertEqual(self.dst.export("sample"), ())

    def test_malformed_extra_duplicate_future_and_expiry(self):
        r = asdict(self.src.add("sample", "fixture"))
        for rows in ([r,r], [dict(r, extra="fixture")], [dict(r, created_at="2027-01-01T00:00:00.000000+00:00")],
                     [dict(r, expires_at=r["created_at"])], [dict(r, id="bad")]):
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                self.dst.restore("sample", rows)
        self.assertEqual(self.dst.export("sample"), ())

    def test_cli_aggregate_only(self):
        self.src.add("sample", "SYNTHETIC_CONTENT_MARKER")
        p = str(Path(self.tmp.name)/"cli.db")
        with patch("sys.stdin", io.StringIO(json.dumps(self.exported()))), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["restore","--db",p,"--namespace","sample"]), 0)
            self.assertEqual(json.loads(out.getvalue())["inserted"], 1)
            self.assertNotIn("SYNTHETIC_CONTENT_MARKER", out.getvalue())
        with patch("sys.stdin", io.StringIO('[{"text":"fixture","text":"duplicate"}]')), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(["restore","--db",p,"--namespace","sample"]), 2)
            self.assertNotIn("duplicate", err.getvalue())
