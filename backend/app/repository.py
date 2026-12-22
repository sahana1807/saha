"""Shared SQLite read/seed helpers for WebGuard."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from app.analyzer import analyze_http_headers, build_contextual_recommendations
from app.config import SAMPLE_EVIDENCE_DIR
from app.database import loads_json, refresh_assessment_status, utc_now_iso
from app.parsers import parse_nmap_xml, parse_raw_http_headers, parse_whatweb_json


def get_target_dict(conn: sqlite3.Connection, target_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM targets WHERE id = ?", (target_id,)).fetchone()
    return dict(row) if row else None


def get_assessment_detail(conn: sqlite3.Connection, assessment_id: int) -> dict[str, Any] | None:
    row = conn.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
    if not row:
        return None
    detail = dict(row)
    detail["target"] = get_target_dict(conn, detail["target_id"])

    nmap_row = conn.execute("SELECT * FROM nmap_results WHERE assessment_id = ?", (assessment_id,)).fetchone()
    if nmap_row:
        d = dict(nmap_row)
        d["ports"] = loads_json(d.pop("ports_json", "[]"), [])
        detail["nmap_result"] = d
    else:
        detail["nmap_result"] = None

    whatweb_row = conn.execute("SELECT * FROM whatweb_results WHERE assessment_id = ?", (assessment_id,)).fetchone()
    if whatweb_row:
        d = dict(whatweb_row)
        d["technologies"] = loads_json(d.pop("technologies_json", "[]"), [])
        detail["whatweb_result"] = d
    else:
        detail["whatweb_result"] = None

    http_row = conn.execute("SELECT * FROM http_results WHERE assessment_id = ?", (assessment_id,)).fetchone()
    if http_row:
        d = dict(http_row)
        d["headers"] = loads_json(d.pop("headers_json", "{}"), {})
        d["findings"] = loads_json(d.pop("findings_json", "[]"), [])
        detail["http_result"] = d
    else:
        detail["http_result"] = None

    obs_rows = conn.execute(
        "SELECT * FROM wireshark_observations WHERE assessment_id = ? ORDER BY COALESCE(frame_number, 999999), id",
        (assessment_id,),
    ).fetchall()
    detail["wireshark_observations"] = [dict(r) for r in obs_rows]

    rep_rows = conn.execute(
        "SELECT id, assessment_id, filename, file_size, generated_at FROM reports WHERE assessment_id = ? ORDER BY id DESC",
        (assessment_id,),
    ).fetchall()
    detail["reports"] = [dict(r) for r in rep_rows]

    detail["recommendations"] = build_contextual_recommendations(
        detail["nmap_result"],
        detail["whatweb_result"],
        detail["http_result"],
        detail["wireshark_observations"],
    )
    return detail


def list_assessments_summary(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT a.*, t.name AS target_name, t.url AS target_url, t.host AS target_host, t.port AS target_port,
               (SELECT COUNT(*) FROM wireshark_observations w WHERE w.assessment_id = a.id) AS wireshark_count,
               (SELECT COUNT(*) FROM reports r WHERE r.assessment_id = a.id) AS report_count
        FROM assessments a
        JOIN targets t ON t.id = a.target_id
        ORDER BY a.id DESC
        """
    ).fetchall()
    return [dict(r) for r in rows]


def seed_sample_lab_data(conn: sqlite3.Connection) -> dict[str, Any]:
    """Load the sanitized sample evidence from `sample_evidence/` into SQLite."""
    now = utc_now_iso()
    target_url = "http://127.0.0.1:8000/"
    existing_target = conn.execute("SELECT id FROM targets WHERE url = ?", (target_url,)).fetchone()
    if existing_target:
        target_id = existing_target["id"]
    else:
        cur = conn.execute(
            """
            INSERT INTO targets (name, url, scheme, host, port, description, environment_note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "WebGuard Local Lab",
                target_url,
                "http",
                "127.0.0.1",
                8000,
                "Default Python http.server practice website served from ~/webguard-lab.",
                "Ubuntu WSL / Loopback Only (127.0.0.1)",
                now,
            ),
        )
        target_id = cur.lastrowid

    cur = conn.execute(
        """
        INSERT INTO assessments (target_id, title, assessor_name, status, overall_note, created_at, updated_at)
        VALUES (?, ?, ?, 'in_progress', ?, ?, ?)
        """,
        (
            target_id,
            "Sample Baseline Lab Assessment",
            "Student Researcher (Demo)",
            "Loaded from sanitized sample_evidence/ files for demonstration and dashboard verification.",
            now,
            now,
        ),
    )
    assessment_id = cur.lastrowid

    nmap_path = SAMPLE_EVIDENCE_DIR / "nmap.xml"
    if nmap_path.exists():
        raw_xml = nmap_path.read_text(encoding="utf-8")
        parsed_nmap = parse_nmap_xml(raw_xml)
        conn.execute(
            """
            INSERT INTO nmap_results (assessment_id, source, raw_xml, scan_args, host_address, host_state, ports_json, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                "Sample Evidence (nmap.xml)",
                raw_xml,
                parsed_nmap["scan_args"],
                parsed_nmap["host_address"],
                parsed_nmap["host_state"],
                json.dumps(parsed_nmap["ports"]),
                parsed_nmap["summary"],
                now,
            ),
        )
        conn.execute("UPDATE assessments SET nmap_status = 'completed' WHERE id = ?", (assessment_id,))

    whatweb_path = SAMPLE_EVIDENCE_DIR / "whatweb.json"
    if whatweb_path.exists():
        raw_json = whatweb_path.read_text(encoding="utf-8")
        parsed_ww = parse_whatweb_json(raw_json)
        conn.execute(
            """
            INSERT INTO whatweb_results (assessment_id, source, raw_json, http_status, technologies_json, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                "Sample Evidence (whatweb.json)",
                raw_json,
                parsed_ww["http_status"],
                json.dumps(parsed_ww["technologies"]),
                parsed_ww["summary"],
                now,
            ),
        )
        conn.execute("UPDATE assessments SET whatweb_status = 'completed' WHERE id = ?", (assessment_id,))

    curl_path = SAMPLE_EVIDENCE_DIR / "curl_headers.txt"
    if curl_path.exists():
        raw_headers = curl_path.read_text(encoding="utf-8")
        parsed_http = parse_raw_http_headers(raw_headers)
        analysis = analyze_http_headers(parsed_http["headers"], scheme="http")
        conn.execute(
            """
            INSERT INTO http_results (assessment_id, source, status_line, status_code, headers_json, findings_json, raw_headers, score, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                assessment_id,
                "Sample Evidence (curl_headers.txt)",
                parsed_http["status_line"],
                parsed_http["status_code"],
                json.dumps(parsed_http["headers"]),
                json.dumps(analysis["findings"]),
                parsed_http["raw_headers"],
                analysis["score"],
                analysis["summary"],
                now,
            ),
        )
        conn.execute(
            "UPDATE assessments SET http_status = 'completed', header_score = ? WHERE id = ?",
            (analysis["score"], assessment_id),
        )

    ws_path = SAMPLE_EVIDENCE_DIR / "wireshark_observations.json"
    if ws_path.exists():
        observations = json.loads(ws_path.read_text(encoding="utf-8"))
        for obs in observations:
            conn.execute(
                """
                INSERT INTO wireshark_observations (
                    assessment_id, frame_number, timestamp, source_ip, source_port,
                    destination_ip, destination_port, protocol, display_filter,
                    packet_summary, observation, wsl_note, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    assessment_id,
                    obs.get("frame_number"),
                    obs.get("timestamp", ""),
                    obs.get("source_ip", "127.0.0.1"),
                    obs.get("source_port"),
                    obs.get("destination_ip", "127.0.0.1"),
                    obs.get("destination_port"),
                    obs.get("protocol", "TCP"),
                    obs.get("display_filter", "tcp.port == 8000"),
                    obs.get("packet_summary", ""),
                    obs.get("observation", ""),
                    obs.get("wsl_note", ""),
                    now,
                ),
            )
        conn.execute("UPDATE assessments SET wireshark_status = 'completed' WHERE id = ?", (assessment_id,))

    refresh_assessment_status(conn, assessment_id)
    return {"target_id": target_id, "assessment_id": assessment_id}
