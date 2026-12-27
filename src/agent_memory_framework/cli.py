"""Local explicit commands; message and query text are read from stdin."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import sqlite3

from . import __version__
from .store import SQLiteMemory, assemble_context


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


class _SafeParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid command arguments; use --help.\n")


def main(argv=None):
    p = _SafeParser(description=__doc__)
    p.add_argument("--version",action="version",version=__version__)
    sub = p.add_subparsers(dest="mode",required=True)
    sub.add_parser("demo")
    for name in ("add","search","export","restore","delete","purge"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--db",required=True)
        cmd.add_argument("--namespace",required=True)
        if name=="delete":
            cmd.add_argument("--id",required=True)
        if name=="add":
            cmd.add_argument("--ttl",type=int)
        if name=="search":
            cmd.add_argument("--limit",type=int,default=10)
    args=p.parse_args(argv)
    try:
        if args.mode=="demo":
            with TemporaryDirectory() as d:
                store=SQLiteMemory(Path(d)/"demo.sqlite3")
                store.add("sample","Synthetic facts about observability and latency",source_ref="fixture-1")
                store.add("other","Private scope test")
                print(json.dumps([asdict(x) for x in assemble_context(store.search("sample","latency"))],indent=2))
                return 0
        # Parse the explicit export before opening the target database.
        restore_rows = None
        if args.mode == "restore":
            raw = sys.stdin.read(4_000_001)
            if len(raw.encode("utf-8")) > 4_000_000:
                raise ValueError("restore input too large")
            restore_rows = json.loads(raw, object_pairs_hook=_unique)
        store=SQLiteMemory(args.db)
        ns=args.namespace
        if args.mode=="add":
            rec=store.add(ns,sys.stdin.read(16_385),ttl_seconds=args.ttl)
            print(json.dumps({"id":rec.id}))
        elif args.mode=="search":
            print(json.dumps([asdict(x) for x in store.search(ns,sys.stdin.read(8193),limit=args.limit)],indent=2))
        elif args.mode=="export":
            print(json.dumps([asdict(x) for x in store.export(ns)],indent=2))
        elif args.mode=="restore":
            print(json.dumps(store.restore(ns, restore_rows)))
        elif args.mode=="delete":
            print(json.dumps({"deleted": store.delete(ns,args.id)}))
        else:
            print(json.dumps({"purged":store.purge_expired(ns)}))
        return 0
    except (ValueError,OSError,sqlite3.Error,RecursionError):
        print("Memory operation failed; no record content logged.",file=sys.stderr)
        return 2
