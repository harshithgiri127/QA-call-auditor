"""SQLite storage for processes (SOP + scorecard), calls/audits and settings."""
import json
import os
import sqlite3
import threading
from datetime import datetime

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(os.path.dirname(__file__)), "data"))
DB_PATH = os.path.join(DATA_DIR, "qa_auditor.db")
UPLOAD_DIR = os.path.join(DATA_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS processes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    lob TEXT DEFAULT '',
    description TEXT DEFAULT '',
    sop_text TEXT DEFAULT '',
    sop_files TEXT DEFAULT '[]',
    scorecard TEXT DEFAULT '[]',
    keyterms TEXT DEFAULT '',
    version INTEGER DEFAULT 1,
    created_at TEXT,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS calls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    call_id TEXT NOT NULL,
    process_id INTEGER,
    advisor TEXT DEFAULT '',
    team_lead TEXT DEFAULT '',
    case_id TEXT DEFAULT '',
    suborder TEXT DEFAULT '',
    call_type TEXT DEFAULT 'Voice',
    call_datetime TEXT DEFAULT '',
    audio_path TEXT DEFAULT '',
    audio_name TEXT DEFAULT '',
    language TEXT DEFAULT '',
    duration REAL DEFAULT 0,
    status TEXT DEFAULT 'Queued',
    error TEXT DEFAULT '',
    transcript TEXT DEFAULT '[]',
    audit TEXT DEFAULT '{}',
    overrides TEXT DEFAULT '{}',
    ai_score REAL,
    final_score REAL,
    sop_compliance REAL,
    fatal INTEGER DEFAULT 0,
    reviewer TEXT DEFAULT '',
    review_comments TEXT DEFAULT '',
    created_at TEXT,
    audited_at TEXT,
    reviewed_at TEXT
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

JSON_FIELDS = {"sop_files", "scorecard", "transcript", "audit", "overrides"}


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def connect():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


def init():
    with _lock, connect() as c:
        c.executescript(SCHEMA)


def _row(r):
    if r is None:
        return None
    d = dict(r)
    for k in JSON_FIELDS:
        if k in d and isinstance(d[k], str):
            try:
                d[k] = json.loads(d[k] or "null")
            except json.JSONDecodeError:
                pass
    return d


def query(sql, params=()):
    with connect() as c:
        return [_row(r) for r in c.execute(sql, params).fetchall()]


def one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


def _enc(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v


def insert(table, data):
    keys = list(data.keys())
    with _lock, connect() as c:
        cur = c.execute(
            f"INSERT INTO {table} ({','.join(keys)}) VALUES ({','.join('?' * len(keys))})",
            [_enc(data[k]) for k in keys],
        )
        return cur.lastrowid


def update(table, row_id, data):
    if not data:
        return
    keys = list(data.keys())
    with _lock, connect() as c:
        c.execute(
            f"UPDATE {table} SET {','.join(k + '=?' for k in keys)} WHERE id=?",
            [_enc(data[k]) for k in keys] + [row_id],
        )


def delete(table, row_id):
    with _lock, connect() as c:
        c.execute(f"DELETE FROM {table} WHERE id=?", (row_id,))


# ---------- settings ----------
DEFAULT_SETTINGS = {
    "gemini_model": os.environ.get("GEMINI_MODEL", "gemini-flash-latest"),
    "sarvam_model": "saaras:v4",
    "sarvam_mode": "transcribe",
    "sarvam_language": "hi-IN",
    "fatal_zeroes_score": "true",
    "company_name": "E-Commerce AI",
    "pass_mark": "85",
}


def get_settings():
    s = dict(DEFAULT_SETTINGS)
    for r in query("SELECT key, value FROM settings"):
        s[r["key"]] = r["value"]
    return s


def save_settings(values: dict):
    with _lock, connect() as c:
        for k, v in values.items():
            if k in DEFAULT_SETTINGS:
                c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, str(v)))
