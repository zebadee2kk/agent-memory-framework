import io
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from adapter_fixture import server
from agent_memory_framework.letta_block import import_block, main
from agent_memory_framework.store import SQLiteMemory

AGENT = "agent-00000000-0000-4000-8000-000000000001"
BLOCK = {"id": "block-00000000-0000-4000-8000-000000000002",
         "label": "preferences", "value": "Synthetic memory fixture.", "hidden": False,
         "metadata": {"ignored": "synthetic-identity"}}


class LettaBlockTest(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.db = Path(self.directory.name) / "memory.sqlite"
        self.selection = {"agent_id": AGENT, "label": "preferences", "namespace": "test-scope",
                          "ttl_seconds": 600, "db_path": self.db, "key": "synthetic-test-key",
                          "confirm_import": True}

    def test_explicit_single_block_and_scope(self):
        with server(BLOCK) as (url, calls):
            record = import_block(base_url=url, **self.selection)
        self.assertEqual(calls, [(f"/v1/agents/{AGENT}/core-memory/blocks/preferences",
                                "Bearer synthetic-test-key")])
        self.assertEqual(record.text, BLOCK["value"])
        self.assertEqual(record.source_ref, "letta:explicit-block")
        self.assertIsNotNone(record.expires_at)
        store = SQLiteMemory(self.db)
        self.assertEqual(store.export("test-scope"), (record,))
        self.assertEqual(store.export("other-scope"), ())

    def test_repeated_import_is_not_sync(self):
        with server(BLOCK) as (url, calls):
            first = import_block(base_url=url, **self.selection)
            second = import_block(base_url=url, **self.selection)
        self.assertNotEqual(first.id, second.id)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(SQLiteMemory(self.db).export("test-scope")), 2)

    def test_requires_confirmation_and_valid_selection(self):
        with server(BLOCK) as (url, calls):
            for changes in [{"confirm_import": False}, {"ttl_seconds": 0}, {"label": "../other"},
                            {"agent_id": "agent-invalid"}, {"namespace": "../other"}, {"key": ""}]:
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    import_block(base_url=url, **{**self.selection, **changes})
            self.assertEqual(calls, [])
        self.assertFalse(self.db.exists())

    def test_reject_wrong_hidden_invalid_and_oversized(self):
        for payload in [{**BLOCK, "label": "other"}, {**BLOCK, "hidden": True},
                        {**BLOCK, "id": "invalid"}, {**BLOCK, "value": " "},
                        {**BLOCK, "value": "x"*16385}, b'{"id":"duplicate","id":"other"}']:
            with self.subTest(payload_type=type(payload)), server(payload) as (url, calls):
                with self.assertRaises(ValueError):
                    import_block(base_url=url, **self.selection)
                self.assertEqual(len(calls), 1)
                self.assertFalse(self.db.exists())

    def test_redirect_error_and_remote_are_rejected(self):
        for status in (302, 403):
            with server(b"synthetic-private-response", status) as (url, calls):
                with self.assertRaises(ValueError) as error:
                    import_block(base_url=url, **self.selection)
                self.assertNotIn("synthetic-private-response", str(error.exception))
                self.assertEqual(len(calls), 1)
        with self.assertRaises(ValueError):
            import_block(base_url="http://example.invalid", **{**self.selection, "allow_remote": True})
        self.assertFalse(self.db.exists())

    def test_wrong_arguments_are_not_repeated(self):
        for arguments in (["--key", "synthetic-secret"], ["synthetic-secret"],
                          ["--ttl-seconds", "synthetic-secret"]):
            out, err = io.StringIO(), io.StringIO()
            with self.subTest(arguments), redirect_stdout(out), redirect_stderr(err):
                with self.assertRaises(SystemExit) as stopped:
                    main(["--base-url", "http://127.0.0.1:1", "--agent-id", AGENT, "--label", "preferences",
                          "--namespace", "test-scope", "--ttl-seconds", "600", "--db", str(self.db), *arguments])
            self.assertEqual(stopped.exception.code, 2)
            self.assertEqual(out.getvalue() + err.getvalue(), "Invalid command arguments; use --help.\n")

    def test_cli_output_does_not_disclose_block_or_identifiers(self):
        with server(BLOCK) as (url, calls), patch.dict(os.environ, {"AI_MEMORY_LETTA_KEY": "synthetic-test-key"}):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                result = main(["--base-url", url, "--agent-id", AGENT, "--label", "preferences",
                               "--namespace", "test-scope", "--ttl-seconds", "600",
                               "--db", str(self.db), "--confirm-import"])
            self.assertEqual(result, 0)
            self.assertEqual(out.getvalue(), '{"imported": 1}\n')
            self.assertEqual(err.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
