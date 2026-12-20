"""Explicitly scoped, local SQLite memory. Stored text is untrusted application data."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Callable, Protocol
import os
import re
import sqlite3
import stat
import uuid

_TOKEN = re.compile(r"[\w]+", re.UNICODE)
_TABLE_SQL = """CREATE TABLE memories (
                    id TEXT PRIMARY KEY, namespace TEXT NOT NULL, text TEXT NOT NULL,
                    source_ref TEXT, created_at TEXT NOT NULL, expires_at TEXT
                )"""
_INDEX_SQL = "CREATE INDEX namespace_created ON memories(namespace, created_at, id)"
_EXPECTED_SCHEMA = {
    ("table", "memories", "memories", _TABLE_SQL),
    ("index", "namespace_created", "memories", _INDEX_SQL),
    ("index", "sqlite_autoindex_memories_1", "memories", None),
}
_SCOPE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}\Z")


def _scope(value: str) -> str:
    if not isinstance(value, str) or not _SCOPE.fullmatch(value):
        raise ValueError("invalid namespace")
    return value


def _bounded(value: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.encode("utf-8")) > limit:
        raise ValueError("invalid or oversized text")
    return value


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _stamp(value: datetime) -> str:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timezone-aware time required")
    try:
        return value.astimezone(timezone.utc).isoformat(timespec="microseconds")
    except (OverflowError, ValueError):
        raise ValueError("invalid timestamp range") from None


def _id(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{32}", value):
        raise ValueError("invalid record ID")
    return value


@dataclass(frozen=True)
class MemoryRecord:
    id: str
    namespace: str
    text: str
    source_ref: str | None
    created_at: str
    expires_at: str | None


@dataclass(frozen=True)
class Match:
    record: MemoryRecord
    score: float


@dataclass(frozen=True)
class ContextItem:
    """Untrusted record fragment plus its provenance; never a system prompt."""
    id: str
    source_ref: str | None
    text: str
    truncated: bool
    trusted: bool = False


class MemoryBackend(Protocol):
    def add(self, namespace: str, text: str, *, source_ref: str | None = None, ttl_seconds: int | None = None) -> MemoryRecord: ...
    def search(self, namespace: str, query: str, *, limit: int = 10) -> tuple[Match, ...]: ...
    def delete(self, namespace: str, record_id: str) -> bool: ...
    def export(self, namespace: str) -> tuple[MemoryRecord, ...]: ...


class SQLiteMemory:
    """Local trusted-host backend. Namespace selection is an application responsibility.

    No network access, implicit ingestion or encryption. Keep the DB in a directory
    controlled by the caller; do not point at an untrusted concurrently writable location.
    """
    def __init__(self, path: str | Path, *, clock: Callable[[], datetime] = _now,
                 max_records: int = 1000):
        if type(max_records) is not int or not 1 <= max_records <= 5000:
            raise ValueError("invalid namespace capacity")
        self.path = Path(path).absolute()
        if self.path.name in ("", ".", "..") or str(path) == ":memory:":
            raise ValueError("persistent file required")
        self._clock, self._max_records = clock, max_records
        self._prepare()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            existing = {tuple(row) for row in db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master")}
            if version == 0:
                if existing:
                    raise ValueError("refusing nonempty unversioned database")
                db.execute(_TABLE_SQL)
                db.execute(_INDEX_SQL)
                db.execute("PRAGMA user_version = 1")
            elif version != 1:
                raise ValueError("unsupported memory schema version")
            elif existing != _EXPECTED_SCHEMA:
                raise ValueError("incompatible database schema")

    def _prepare(self):
        if self.path.parent.is_symlink() or not self.path.parent.is_dir():
            raise ValueError("use an existing trusted directory")
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        try:
            fd = os.open(self.path, flags, 0o600)
        except FileExistsError:
            info = self.path.lstat()
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("memory path must be a regular file")
            if os.name == "posix" and info.st_mode & 0o077:
                raise ValueError("memory file must not be group/world accessible")
        else:
            os.close(fd)

    def _connect(self):
        db = sqlite3.connect(str(self.path), timeout=5)
        db.row_factory = sqlite3.Row
        return _ClosingConnection(db)

    def add(self, namespace: str, text: str, *, source_ref: str | None = None,
            ttl_seconds: int | None = None) -> MemoryRecord:
        _scope(namespace); _bounded(text, 16_384)
        if source_ref is not None:
            _bounded(source_ref, 256)
        if ttl_seconds is not None and (type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 365 * 86400):
            raise ValueError("invalid TTL")
        now = self._clock()
        created = _stamp(now)
        now = datetime.fromisoformat(created)  # elapsed TTL must use UTC across DST
        try:
            expiry = _stamp(now + timedelta(seconds=ttl_seconds)) if ttl_seconds else None
        except OverflowError:
            raise ValueError("invalid expiry range") from None
        record = MemoryRecord(uuid.uuid4().hex, namespace, text, source_ref, created, expiry)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            # Purge expired rows in this namespace only.
            db.execute("DELETE FROM memories WHERE namespace COLLATE BINARY=? AND expires_at<=?", (namespace, _stamp(now)))
            if db.execute("SELECT COUNT(*) FROM memories WHERE namespace COLLATE BINARY=?", (namespace,)).fetchone()[0] >= self._max_records:
                raise ValueError("namespace capacity exceeded")
            db.execute("INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?)",
                       (record.id,record.namespace,record.text,record.source_ref,record.created_at,record.expires_at))
        return record

    def restore(self, namespace: str, rows: list[dict]) -> dict[str, int]:
        """Restore this package's explicit export, atomically, into the same namespace.

        Preserve IDs and original expiry; identical active records are no-ops.
        Never ingest a wider scope or extend TTL. Callers control the trusted DB.
        """
        _scope(namespace)
        if not isinstance(rows, list) or len(rows) > 1000:
            raise ValueError("invalid restore batch")
        now = _stamp(self._clock())
        records = []
        seen = set()
        total_bytes = 0
        for row in rows:
            if not isinstance(row, dict) or set(row) != set(MemoryRecord.__dataclass_fields__):
                raise ValueError("invalid restore fields")
            rec = MemoryRecord(**row)
            _id(rec.id)
            if rec.id in seen or rec.namespace != namespace:
                raise ValueError("duplicate or wrong namespace")
            seen.add(rec.id)
            _bounded(rec.text, 16_384)
            total_bytes += len(rec.text.encode("utf-8"))
            if rec.source_ref is not None:
                _bounded(rec.source_ref, 256)
                total_bytes += len(rec.source_ref.encode("utf-8"))
            if total_bytes > 4_000_000:
                raise ValueError("restore payload too large")
            try:
                created = datetime.fromisoformat(rec.created_at)
                if _stamp(created) != rec.created_at or rec.created_at > now:
                    raise ValueError("invalid creation timestamp")
                if rec.expires_at is not None:
                    expiry = datetime.fromisoformat(rec.expires_at)
                    if _stamp(expiry) != rec.expires_at or not timedelta(0) < expiry-created <= timedelta(days=365):
                        raise ValueError("invalid expiry timestamp")
            except (TypeError, ValueError, OverflowError):
                raise ValueError("invalid restore timestamp") from None
            records.append(rec)
        counts = {"inserted": 0, "unchanged": 0, "expired": 0}
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            active = db.execute("SELECT COUNT(*) FROM memories WHERE namespace COLLATE BINARY=? AND (expires_at IS NULL OR expires_at>?)", (namespace, now)).fetchone()[0]
            if active > self._max_records:
                raise ValueError("namespace exceeds configured capacity")
            for rec in records:
                if rec.expires_at is not None and rec.expires_at <= now:
                    counts["expired"] += 1
                    continue
                existing = db.execute("SELECT id,namespace,text,source_ref,created_at,expires_at FROM memories WHERE id=?", (rec.id,)).fetchone()
                if existing is not None:
                    if MemoryRecord(*existing) != rec:
                        raise ValueError("restore record conflict")
                    counts["unchanged"] += 1
                    continue
                if active >= self._max_records:
                    raise ValueError("namespace capacity exceeded")
                db.execute("INSERT INTO memories VALUES (?, ?, ?, ?, ?, ?)", (rec.id, rec.namespace, rec.text, rec.source_ref, rec.created_at, rec.expires_at))
                active += 1
                counts["inserted"] += 1
        return counts

    def _rows(self, namespace: str) -> tuple[MemoryRecord, ...]:
        _scope(namespace)
        with self._connect() as db:
            rows = db.execute("""SELECT id,namespace,text,source_ref,created_at,expires_at FROM memories
                WHERE namespace COLLATE BINARY=? AND (expires_at IS NULL OR expires_at>?)
                ORDER BY created_at DESC,id ASC LIMIT ?""",
                (namespace, _stamp(self._clock()), self._max_records + 1)).fetchall()
        if len(rows) > self._max_records:
            raise ValueError("namespace exceeds configured capacity")
        records = []
        for row in rows:
            rec = MemoryRecord(*row)
            try:
                _id(rec.id)
                if rec.namespace != namespace:
                    raise ValueError("unexpected namespace")
                _bounded(rec.text, 16_384)
                if rec.source_ref is not None:
                    _bounded(rec.source_ref, 256)
                created = datetime.fromisoformat(rec.created_at)
                if _stamp(created) != rec.created_at:
                    raise ValueError("invalid creation timestamp")
                if rec.expires_at is not None:
                    expires = datetime.fromisoformat(rec.expires_at)
                    if _stamp(expires) != rec.expires_at or not timedelta(0) < expires-created <= timedelta(days=365):
                        raise ValueError("invalid expiry timestamp")
            except (TypeError, ValueError, OverflowError):
                raise ValueError("incompatible memory record") from None
            records.append(rec)
        return tuple(records)

    def export(self, namespace: str) -> tuple[MemoryRecord, ...]:
        """Explicitly returns visible contents to the chosen caller; never automatic."""
        return self._rows(namespace)

    def search(self, namespace: str, query: str, *, limit: int = 10) -> tuple[Match, ...]:
        _scope(namespace); _bounded(query, 8192)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("invalid result limit")
        terms = set(_TOKEN.findall(query.casefold()))
        if not terms:
            return ()
        scored = []
        for row in self._rows(namespace):
            words = set(_TOKEN.findall(row.text.casefold()))
            shared = len(terms & words)
            if shared:
                scored.append(Match(row, shared / len(terms | words)))
        # Stable ordering for equal scores: newest first, then record ID.
        scored.sort(key=lambda m: m.record.id)
        scored.sort(key=lambda m: m.record.created_at, reverse=True)
        scored.sort(key=lambda m: m.score, reverse=True)
        return tuple(scored[:limit])

    def delete(self, namespace: str, record_id: str) -> bool:
        _scope(namespace); _id(record_id)
        with self._connect() as db:
            cursor = db.execute("DELETE FROM memories WHERE namespace COLLATE BINARY=? AND id=?", (namespace,record_id))
            return cursor.rowcount == 1

    def purge_expired(self, namespace: str) -> int:
        _scope(namespace)
        with self._connect() as db:
            return db.execute("DELETE FROM memories WHERE namespace COLLATE BINARY=? AND expires_at<=?",(namespace,_stamp(self._clock()))).rowcount


class _ClosingConnection:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        self.db.__enter__()
        return self.db

    def __exit__(self, *exc):
        try:
            return self.db.__exit__(*exc)
        finally:
            self.db.close()


def assemble_context(matches: tuple[Match, ...], *, max_chars: int = 4000,
                     max_items: int = 10) -> tuple[ContextItem, ...]:
    if type(max_chars) is not int or not 1 <= max_chars <= 100_000 or type(max_items) is not int or not 1 <= max_items <= 100:
        raise ValueError("invalid context bounds")
    left = max_chars
    result = []
    for match in matches[:max_items]:
        if left <= 0:
            break
        text = match.record.text[:left]
        result.append(ContextItem(match.record.id, match.record.source_ref, text, len(text)<len(match.record.text)))
        left -= len(text)
    return tuple(result)
