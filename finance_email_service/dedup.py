"""Durable per-profile idempotency guard with explicit SQLite cleanup."""
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone

KEY = re.compile(r'^[A-Za-z0-9_.:-]{1,160}$')


def claim(folder, key, operation_id):
    if not isinstance(key, str) or not KEY.fullmatch(key):
        raise ValueError('idempotency_key must be 1-160 safe characters.')
    folder.mkdir(parents=True, exist_ok=True)
    # sqlite3.Connection's own context manager commits/rolls back but DOES NOT close.
    with closing(sqlite3.connect(folder / 'send_guard.sqlite3', timeout=15)) as db:
        db.execute('PRAGMA busy_timeout=15000')
        with db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS attempts (key TEXT PRIMARY KEY, operation_id TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL)')
            previous = db.execute('SELECT operation_id,status FROM attempts WHERE key=?', (key,)).fetchone()
            if previous:
                return previous
            db.execute('INSERT INTO attempts VALUES (?,?,?,?)',
                       (key, operation_id, 'CLAIMED', datetime.now(timezone.utc).isoformat()))
            return None


def finish(folder, key, status):
    with closing(sqlite3.connect(folder / 'send_guard.sqlite3', timeout=15)) as db:
        with db:
            db.execute('UPDATE attempts SET status=? WHERE key=?', (status, key))
