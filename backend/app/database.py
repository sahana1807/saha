"""SQLite database initialization and helpers for WebGuard."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from app.config import DB_PATH, ensure_directories


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS targets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    scheme TEXT NOT NULL,
    host TEXT NOT NULL,
    port INTEGER NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    environment_note TEXT NOT NULL DEFAULT 'Local Lab (127.0.0.1 / WSL)',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    assessor_name TEXT NOT NULL DEFAULT 'Student Researcher',
    status TEXT NOT NULL DEFAULT 'in_progress',
    overall_note TEXT NOT NULL DEFAULT '',
    nmap_status TEXT NOT NULL DEFAULT 'pending',
    whatweb_status TEXT NOT NULL DEFAULT 'pending',
    http_status TEXT NOT NULL DEFAULT 'pending',
    wireshark_status TEXT NOT NULL DEFAULT 'pending',
    header_score INTEGER,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (target_id) REFERENCES targets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS nmap_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL UNIQUE,
    source TEXT NOT NULL,
    raw_xml TEXT NOT NULL,
    scan_args TEXT NOT NULL DEFAULT '',
    host_address TEXT NOT NULL DEFAULT '',
    host_state TEXT NOT NULL DEFAULT 'unknown',
    ports_json TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS whatweb_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL UNIQUE,
    source TEXT NOT NULL,
    raw_json TEXT NOT NULL,
    http_status INTEGER,
    technologies_json TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS http_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL UNIQUE,
    source TEXT NOT NULL,
    status_line TEXT NOT NULL DEFAULT '',
    status_code INTEGER,
    headers_json TEXT NOT NULL DEFAULT '{}',
    findings_json TEXT NOT NULL DEFAULT '[]',
    raw_headers TEXT NOT NULL DEFAULT '',
    score INTEGER NOT NULL DEFAULT 0,
    summary TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS wireshark_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL,
    frame_number INTEGER,
    timestamp TEXT NOT NULL DEFAULT '',
    source_ip TEXT NOT NULL DEFAULT '127.0.0.1',
    source_port INTEGER,
    destination_ip TEXT NOT NULL DEFAULT '127.0.0.1',
    destination_port INTEGER,
    protocol TEXT NOT NULL DEFAULT 'TCP',
    display_filter TEXT NOT NULL DEFAULT 'tcp.port == 8000',
    packet_summary TEXT NOT NULL,
    observation TEXT NOT NULL,
    wsl_note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    file_path TEXT NOT NULL,
    file_size INTEGER NOT NULL DEFAULT 0,
    generated_at TEXT NOT NULL,
    FOREIGN KEY (assessment_id) REFERENCES assessments(id) ON DELETE CASCADE
);
"""


def init_db(db_path: Path | None = None) -> None:
    """Create database tables if they do not exist."""
    ensure_directories()
    target_path = Path(db_path) if db_path else DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(target_path)) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA_SQL)
        conn.commit()


@contextmanager
def get_db(db_path: Path | None = None) -> Generator[sqlite3.Connection, None, None]:
    target_path = Path(db_path) if db_path else DB_PATH
    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def refresh_assessment_status(conn: sqlite3.Connection, assessment_id: int) -> None:
    """Update overall assessment status based on recorded evidence modules."""
    row = conn.execute(
        """
        SELECT nmap_status, whatweb_status, http_status, wireshark_status
        FROM assessments WHERE id = ?
        """,
        (assessment_id,),
    ).fetchone()
    if not row:
        return
    statuses = [row["nmap_status"], row["whatweb_status"], row["http_status"], row["wireshark_status"]]
    completed = sum(1 for s in statuses if s == "completed")
    if completed == 4:
        overall = "completed"
    elif completed >= 1:
        overall = "partial"
    elif any(s == "error" for s in statuses):
        overall = "attention"
    else:
        overall = "in_progress"
    conn.execute(
        "UPDATE assessments SET status = ?, updated_at = ? WHERE id = ?",
        (overall, utc_now_iso(), assessment_id),
    )


def loads_json(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return default
