"""The store when its file is busy, damaged, or left behind by a crash."""
import contextlib
import io
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

import agent_memory_framework
from agent_memory_framework.cli import main
from agent_memory_framework.store import SQLiteMemory

SOURCE = str(Path(agent_memory_framework.__file__).resolve().parents[1])

# Adds rows in one uncommitted transaction until SQLite has written some of them to the
# database file, then ends the process at once, as a crash or power cut would.
CRASH = """
import os, sys
from agent_memory_framework.store import SQLiteMemory
store = SQLiteMemory(sys.argv[1])
db = store._connect().db
db.execute("PRAGMA cache_size = 5")
db.execute("BEGIN IMMEDIATE")
db.execute("DELETE FROM memories")
before = os.path.getsize(sys.argv[1])
for number in range(500):
    db.execute("INSERT INTO memories VALUES (?, 'alpha', ?, NULL, '2026-01-01T00:00:00.000000+00:00', NULL)",
               (f"{number:032x}", "unfinished " * 200))
spilled = os.path.getsize(sys.argv[1]) > before and os.path.getsize(sys.argv[1] + "-journal") > 0
os._exit(17 if spilled else 1)
"""

WRITER = """
import sys
from agent_memory_framework.store import SQLiteMemory
store = SQLiteMemory(sys.argv[1])
for number in range(15):
    store.add("alpha", f"{sys.argv[2]} {number}")
"""


def start(script, *arguments):
    env = os.environ | {"PYTHONPATH": SOURCE}
    return subprocess.Popen([sys.executable, "-c", script, *arguments], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "MARK-memory.sqlite3"

    def run_cli(self, *arguments, text=""):
        out, err = io.StringIO(), io.StringIO()
        with patch("sys.stdin", io.StringIO(text)), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main([*arguments, "--db", str(self.path), "--namespace", "alpha"])
        return code, out.getvalue(), err.getvalue()

    def test_crash_during_a_write_loses_nothing_that_was_saved(self):
        store = SQLiteMemory(self.path)
        saved = {store.add("alpha", f"saved {number}") for number in range(5)}
        process = start(CRASH, str(self.path))
        _, errors = process.communicate(timeout=60)
        self.assertEqual(process.returncode, 17, errors)
        reopened = SQLiteMemory(self.path)
        self.assertEqual(set(reopened.export("alpha")), saved)
        reopened.add("alpha", "after the crash")
        self.assertEqual(len(reopened.export("alpha")), 6)

    def test_processes_can_create_and_write_one_store_together(self):
        writers = [start(WRITER, str(self.path), f"writer{number}") for number in range(4)]
        for writer in writers:
            _, errors = writer.communicate(timeout=60)
            self.assertEqual(writer.returncode, 0, errors)
        texts = {record.text for record in SQLiteMemory(self.path).export("alpha")}
        self.assertEqual(texts, {f"writer{w} {n}" for w in range(4) for n in range(15)})

    def test_simultaneous_writes_cannot_pass_the_limit(self):
        store = SQLiteMemory(self.path, max_records=5)

        def add(number):
            try:
                store.add("alpha", f"text {number}")
            except ValueError:
                return "refused"
            return "saved"
        with ThreadPoolExecutor(8) as pool:
            results = list(pool.map(add, range(40)))
        self.assertEqual((results.count("saved"), results.count("refused")), (5, 35))
        self.assertEqual(len(store.export("alpha")), 5)

    def test_busy_store_fails_clearly_and_works_again_afterwards(self):
        store = SQLiteMemory(self.path)
        kept = store.add("alpha", "kept")
        connect = sqlite3.connect
        with contextlib.closing(connect(self.path)) as other:
            other.execute("BEGIN EXCLUSIVE")
            # Same behaviour as the real five second wait, only shorter.
            with patch("agent_memory_framework.store.sqlite3.connect",
                       lambda path, timeout: connect(path, timeout=0.05)):
                with self.assertRaises(sqlite3.OperationalError):
                    store.add("alpha", "MARK text")
                with self.assertRaises(sqlite3.OperationalError):
                    store.search("alpha", "kept")
                code, out, err = self.run_cli("add", text="MARK text")
            self.assertEqual((code, out), (2, ""))
            self.assertNotIn("MARK", err)
            other.rollback()
        self.assertEqual(store.export("alpha"), (kept,))

    def test_damaged_file_is_refused_and_left_as_it_was(self):
        SQLiteMemory(self.path).add("alpha", "text")
        damaged = b"not a database, MARK " * 500
        self.path.write_bytes(damaged)
        with self.assertRaises(sqlite3.DatabaseError):
            SQLiteMemory(self.path)
        code, out, err = self.run_cli("export")
        self.assertEqual((code, out), (2, ""))
        self.assertNotIn("MARK", err)
        self.assertEqual(self.path.read_bytes(), damaged)

    def test_missing_folder_is_refused_and_not_created(self):
        self.path = self.path.parent / "absent" / "memory.sqlite3"
        with self.assertRaises(ValueError):
            SQLiteMemory(self.path)
        self.assertEqual(self.run_cli("export")[0], 2)
        self.assertFalse(self.path.parent.exists())


if __name__ == "__main__":
    unittest.main()
