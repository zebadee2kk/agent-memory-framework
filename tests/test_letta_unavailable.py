"""The optional import when the other server is down, slow or broken."""
import contextlib
import io
import os
import socket
import threading
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from agent_memory_framework import _adapter_http
from agent_memory_framework.letta_block import KEY_ENV, import_block, main
from agent_memory_framework.store import SQLiteMemory

AGENT = "agent-00000000-0000-4000-8000-000000000001"


@contextlib.contextmanager
def raw_server(answer):
    """Accept one connection at a time, read the request, send `answer`, then close.

    With `answer` None, keep the connection open and send nothing.
    """
    done = threading.Event()
    with socket.create_server(("127.0.0.1", 0)) as listener:
        listener.settimeout(0.05)

        def serve():
            while not done.is_set():
                try:
                    connection, _ = listener.accept()
                except TimeoutError:
                    continue
                with connection, contextlib.suppress(OSError):
                    connection.settimeout(5)
                    connection.recv(65536)
                    if answer is None:
                        done.wait(5)
                    else:
                        connection.sendall(answer)
        thread = threading.Thread(target=serve)
        thread.start()
        try:
            yield f"http://127.0.0.1:{listener.getsockname()[1]}"
        finally:
            done.set()
            thread.join()


def http(status, body, length=None):
    return f"HTTP/1.1 {status} X\r\nContent-Length: {length or len(body)}\r\n\r\n".encode() + body


class UnavailableServerTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "memory.sqlite3"

    def attempt(self, url):
        with self.assertRaises(ValueError) as caught:
            import_block(base_url=url, agent_id=AGENT, label="preferences", namespace="alpha",
                         ttl_seconds=600, db_path=self.path, key="MARK-key", confirm_import=True)
        self.assertNotIn("MARK", str(caught.exception))

    def check_every_failure(self):
        with socket.socket() as unused:
            unused.bind(("127.0.0.1", 0))
            with self.subTest("nothing listening"):
                self.attempt(f"http://127.0.0.1:{unused.getsockname()[1]}")
        answers = {
            "closes without an answer": b"",
            "not HTTP": b"MARK\r\n\r\n",
            "stops part way": http(200, b'{"id": "MARK', length=500),
            "service unavailable": http(503, b"MARK"),
            "too many requests": http(429, b"MARK"),
            "not JSON": http(200, b"MARK"),
        }
        for name, answer in answers.items():
            with self.subTest(name), raw_server(answer) as url:
                self.attempt(url)

    def test_no_store_is_created(self):
        self.check_every_failure()
        self.assertFalse(self.path.exists())

    def test_existing_store_is_unchanged(self):
        store = SQLiteMemory(self.path)
        kept = store.add("alpha", "kept")
        self.check_every_failure()
        self.assertEqual(store.export("alpha"), (kept,))

    def test_server_that_never_answers_is_given_up_on(self):
        build = _adapter_http.urllib.request.build_opener

        def impatient(*handlers):
            opener = build(*handlers)
            wait = opener.open
            # The real limit is ten seconds; it must be passed, and it must be enforced.
            opener.open = lambda request, timeout: wait(request, timeout=timeout / 50)
            return opener
        with raw_server(None) as url, patch.object(_adapter_http.urllib.request, "build_opener", impatient):
            started = time.monotonic()
            self.attempt(url)
            # The server would hang up by itself only after five seconds.
            self.assertLess(time.monotonic() - started, 3)
        self.assertFalse(self.path.exists())

    def test_command_line_reports_a_fixed_message(self):
        out, err = io.StringIO(), io.StringIO()
        with raw_server(http(503, b"MARK")) as url, patch.dict(os.environ, {KEY_ENV: "MARK-key"}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--base-url", url, "--agent-id", AGENT, "--label", "preferences",
                         "--namespace", "alpha", "--ttl-seconds", "600", "--db", str(self.path),
                         "--confirm-import"])
        self.assertEqual((code, out.getvalue()), (1, ""))
        self.assertEqual(err.getvalue(), "Block import failed; no response or credential logged.\n")


if __name__ == "__main__":
    unittest.main()
