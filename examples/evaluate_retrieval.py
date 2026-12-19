"""Tiny deterministic synthetic regression, not a general retrieval benchmark."""
from pathlib import Path
from tempfile import TemporaryDirectory
from agent_memory_framework.store import SQLiteMemory

with TemporaryDirectory() as d:
    store = SQLiteMemory(Path(d) / "fixture.sqlite3")
    rows = {
        "astronomy": "astronomy planets orbit",
        "botany": "botany leaves stems",
        "networking": "networking packet routing",
    }
    for name, text in rows.items():
        store.add("fixtures", text, source_ref=name)
    correct = sum(store.search("fixtures", query, limit=1)[0].record.source_ref == query for query in rows)
    print(f"Top-1 synthetic regression: {correct}/{len(rows)}")
    raise SystemExit(correct != len(rows))
