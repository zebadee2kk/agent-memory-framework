"""Import one explicitly approved Letta memory block into a local namespace."""
from __future__ import annotations

import json
import os
import re
import sqlite3
import sys

from ._adapter_http import get_json, origin
from .cli import _SafeParser
from .store import SQLiteMemory, _scope, _bounded

KEY_ENV = "AI_MEMORY_LETTA_KEY"
_UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\Z")


def _selection(agent_id, label, namespace, ttl_seconds):
    if not isinstance(agent_id, str) or not re.fullmatch("agent-" + _UUID, agent_id):
        raise ValueError("invalid agent ID")
    if not isinstance(label, str) or not _LABEL.fullmatch(label):
        raise ValueError("invalid block label")
    _scope(namespace)
    if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 365 * 86400:
        raise ValueError("explicit valid TTL required")


def _block(payload, label):
    if not isinstance(payload, dict):
        raise ValueError("invalid block response")
    block_id = payload.get("id")
    if not isinstance(block_id, str) or not re.fullmatch("block-" + _UUID, block_id):
        raise ValueError("invalid block ID")
    if payload.get("label") is not None and payload["label"] != label:
        raise ValueError("unexpected block label")
    visibility = payload.get("hidden")
    if visibility is not None and visibility is not False:
        raise ValueError("hidden or invalid block")
    try:
        return _bounded(payload.get("value"), 16_384)
    except (ValueError, UnicodeError):
        raise ValueError("invalid block text") from None


def import_block(*, base_url, agent_id, label, namespace, ttl_seconds, db_path, key,
                 confirm_import=False, allow_remote=False):
    """Read one block; write one explicit local record, never mutate the server."""
    if confirm_import is not True:
        raise ValueError("explicit import confirmation required")
    _selection(agent_id, label, namespace, ttl_seconds)
    url = origin(base_url, allow_remote) + f"/v1/agents/{agent_id}/core-memory/blocks/{label}"
    value = _block(get_json(url, key, 128*1024), label)
    # Only open/create the local store after a successful validated retrieval.
    # Retain a generic source marker, not the remote agent or block identifier.
    return SQLiteMemory(db_path).add(namespace, value, source_ref="letta:explicit-block",
                                    ttl_seconds=ttl_seconds)


def main(argv=None):
    parser = _SafeParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--ttl-seconds", type=int, required=True)
    parser.add_argument("--db", required=True)
    parser.add_argument("--confirm-import", action="store_true")
    parser.add_argument("--allow-remote", action="store_true")
    args = parser.parse_args(argv)
    try:
        import_block(base_url=args.base_url, agent_id=args.agent_id, label=args.label,
                     namespace=args.namespace, ttl_seconds=args.ttl_seconds, db_path=args.db,
                     key=os.environ.get(KEY_ENV), confirm_import=args.confirm_import,
                     allow_remote=args.allow_remote)
    except (ValueError, OSError, sqlite3.Error):
        print("Block import failed; no response or credential logged.", file=sys.stderr)
        return 1
    print(json.dumps({"imported": 1}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
