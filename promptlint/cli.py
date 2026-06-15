"""Argument handling, reporting, and sqlite run history for promptlint."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from promptlint import rules

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    files INTEGER NOT NULL,
    findings INTEGER NOT NULL,
    tokens INTEGER NOT NULL
)
"""


class HistoryStore:
    """Append-only run log kept in a single sqlite file."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def record(self, files, findings, tokens):
        stamp = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        with self.conn:
            self.conn.execute(
                "INSERT INTO runs (started_at, files, findings, tokens) VALUES (?, ?, ?, ?)",
                (stamp, files, findings, tokens),
            )
        return stamp

    def recent(self, limit=10):
        rows = self.conn.execute(
            "SELECT started_at, files, findings, tokens FROM runs ORDER BY id DESC LIMIT ?",
            (max(1, int(limit)),),
        )
        return [dict(row) for row in rows]

    def close(self):
        self.conn.close()


def build_parser():
    parser = argparse.ArgumentParser(prog="promptlint", description="Lint prompt markdown files.")
    parser.add_argument("paths", nargs="*", type=Path, help="prompt files or directories")
    parser.add_argument("--max-tokens", type=int, default=rules.DEFAULT_MAX_TOKENS)
    parser.add_argument("--max-line", type=int, default=rules.DEFAULT_MAX_LINE)
    parser.add_argument("--json", action="store_true", help="print findings as JSON")
    parser.add_argument("--db", type=Path, help="sqlite file used for run history")
    parser.add_argument("--history", type=int, metavar="N", help="print the last N runs and exit")
    return parser


def expand_paths(paths):
    files = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.rglob("*.md")))
        else:
            files.append(path)
    return files


def print_history(store, limit):
    for row in store.recent(limit):
        print(
            f"{row['started_at']}  files={row['files']}  "
            f"findings={row['findings']}  tokens={row['tokens']}"
        )


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.history is not None:
        if args.db is None:
            parser.error("--history requires --db")
        store = HistoryStore(args.db)
        try:
            print_history(store, args.history)
        finally:
            store.close()
        return EXIT_OK
    if not args.paths:
        parser.error("at least one prompt file or directory is required")
    files = expand_paths(args.paths)
    if not files:
        print("promptlint: no markdown files found", file=sys.stderr)
        return EXIT_USAGE
    findings = []
    tokens = 0
    for path in files:
        if not path.is_file():
            print(f"promptlint: cannot read {path}", file=sys.stderr)
            return EXIT_USAGE
        text = path.read_text(encoding="utf-8", errors="replace")
        tokens += rules.estimate_tokens(text)
        findings.extend(rules.lint_text(text, str(path), args.max_line, args.max_tokens))
    if args.json:
        print(json.dumps([item.as_dict() for item in findings], indent=2))
    else:
        for item in findings:
            print(f"{item.path}:{item.line}: {item.rule}: {item.message}")
        print(f"checked {len(files)} file(s), {tokens} estimated tokens, {len(findings)} finding(s)")
    if args.db is not None:
        store = HistoryStore(args.db)
        try:
            store.record(len(files), len(findings), tokens)
        finally:
            store.close()
    return EXIT_FINDINGS if findings else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
