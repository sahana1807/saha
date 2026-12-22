"""Evidence import routes: Nmap XML, WhatWeb JSON, raw HTTP headers, and Wireshark notes."""

from __future__ import annotations

import json
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.analyzer import analyze_http_headers
from app.config import MAX_EVIDENCE_BYTES
from app.database import get_db, refresh_assessment_status, utc_now_iso
from app.models import RawHeadersInput, WiresharkObservationCreate
from app.parsers import parse_nmap_xml, parse_raw_http_headers, parse_whatweb_json
from app.repository import get_assessment_detail

router = APIRouter(prefix="/api/assessments/{assessment_id}", tags=["Evidence"])


async def _read_upload_text(file: UploadFile) -> str:
    content = await file.read()
    if len(content) > MAX_EVIDENCE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Evidence file exceeds the 2 MB safety limit.",
        )
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded evidence file is empty.")
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=400,
            detail="Evidence file must be valid UTF-8 text (XML, JSON, or plain text).",
        ) from exc


@router.post("/evidence/nmap")
async def upload_nmap_xml(assessment_id: int, file: UploadFile = File(...)) -> dict:
    raw_xml = await _read_upload_text(file)
    try:
        parsed = parse_nmap_xml(raw_xml)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with get_db() as conn:
        exists = conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        filename = (file.filename or "nmap.xml")[:100]
        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO nmap_results (assessment_id, source, raw_xml, scan_args, host_address, host_state, ports_json, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(assessment_id) DO UPDATE SET
                source = excluded.source,
                raw_xml = excluded.raw_xml,
                scan_args = excluded.scan_args,
                host_address = excluded.host_address,
                host_state = excluded.host_state,
                ports_json = excluded.ports_json,
                summary = excluded.summary,
                created_at = excluded.created_at
            """,
            (
                assessment_id,
                f"Imported File ({filename})",
                raw_xml,
                parsed["scan_args"],
                parsed["host_address"],
                parsed["host_state"],
                json.dumps(parsed["ports"]),
                parsed["summary"],
                now,
            ),
        )
        conn.execute("UPDATE assessments SET nmap_status = 'completed' WHERE id = ?", (assessment_id,))
        refresh_assessment_status(conn, assessment_id)
        return get_assessment_detail(conn, assessment_id)


@router.post("/evidence/whatweb")
async def upload_whatweb_json(assessment_id: int, file: UploadFile = File(...)) -> dict:
    raw_json = await _read_upload_text(file)
    try:
        parsed = parse_whatweb_json(raw_json)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with get_db() as conn:
        exists = conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        filename = (file.filename or "whatweb.json")[:100]
        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO whatweb_results (assessment_id, source, raw_json, http_status, technologies_json, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(assessment_id) DO UPDATE SET
                source = excluded.source,
                raw_json = excluded.raw_json,
                http_status = excluded.http_status,
                technologies_json = excluded.technologies_json,
                summary = excluded.summary,
                created_at = excluded.created_at
            """,
            (
                assessment_id,
                f"Imported File ({filename})",
                raw_json,
                parsed["http_status"],
                json.dumps(parsed["technologies"]),
                parsed["summary"],
                now,
            ),
        )
        conn.execute("UPDATE assessments SET whatweb_status = 'completed' WHERE id = ?", (assessment_id,))
        refresh_assessment_status(conn, assessment_id)
        return get_assessment_detail(conn, assessment_id)


@router.post("/evidence/http-headers")
def import_raw_http_headers(assessment_id: int, payload: RawHeadersInput) -> dict:
    try:
        parsed = parse_raw_http_headers(payload.raw_headers)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with get_db() as conn:
        row = conn.execute(
            """
            SELECT a.id, t.scheme
            FROM assessments a JOIN targets t ON t.id = a.target_id
            WHERE a.id = ?
            """,
            (assessment_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        analysis = analyze_http_headers(parsed["headers"], scheme=row["scheme"])
        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO http_results (assessment_id, source, status_line, status_code, headers_json, findings_json, raw_headers, score, summary, created_at)
            VALUES (?, 'Manual curl -I Input', ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(assessment_id) DO UPDATE SET
                source = excluded.source,
                status_line = excluded.status_line,
                status_code = excluded.status_code,
                headers_json = excluded.headers_json,
                findings_json = excluded.findings_json,
                raw_headers = excluded.raw_headers,
                score = excluded.score,
                summary = excluded.summary,
                created_at = excluded.created_at
            """,
            (
                assessment_id,
                parsed["status_line"],
                parsed["status_code"],
                json.dumps(parsed["headers"]),
                json.dumps(analysis["findings"]),
                parsed["raw_headers"],
                analysis["score"],
                analysis["summary"],
                now,
            ),
        )
        conn.execute(
            "UPDATE assessments SET http_status = 'completed', header_score = ? WHERE id = ?",
            (analysis["score"], assessment_id),
        )
        refresh_assessment_status(conn, assessment_id)
        return get_assessment_detail(conn, assessment_id)


@router.post("/evidence/wireshark", status_code=status.HTTP_201_CREATED)
def add_wireshark_observation(assessment_id: int, payload: WiresharkObservationCreate) -> dict:
    with get_db() as conn:
        exists = conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        now = utc_now_iso()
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
                payload.frame_number,
                payload.timestamp.strip(),
                payload.source_ip.strip() or "127.0.0.1",
                payload.source_port,
                payload.destination_ip.strip() or "127.0.0.1",
                payload.destination_port,
                payload.protocol.strip().upper(),
                payload.display_filter.strip() or "tcp.port == 8000",
                payload.packet_summary.strip(),
                payload.observation.strip(),
                payload.wsl_note.strip(),
                now,
            ),
        )
        conn.execute("UPDATE assessments SET wireshark_status = 'completed' WHERE id = ?", (assessment_id,))
        refresh_assessment_status(conn, assessment_id)
        return get_assessment_detail(conn, assessment_id)


@router.post("/evidence/wireshark/import")
async def import_wireshark_json(assessment_id: int, file: UploadFile = File(...)) -> dict:
    raw = await _read_upload_text(file)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid Wireshark JSON file: {exc.msg}") from exc

    if isinstance(data, dict):
        items = [data]
    elif isinstance(data, list) and all(isinstance(i, dict) for i in data):
        items = data
    else:
        raise HTTPException(status_code=400, detail="Expected a JSON array of Wireshark observation objects.")

    if not items:
        raise HTTPException(status_code=400, detail="Wireshark JSON file contains no observations.")

    with get_db() as conn:
        exists = conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        now = utc_now_iso()
        for obs in items:
            summary = str(obs.get("packet_summary", "")).strip()
            note = str(obs.get("observation", "")).strip()
            if not summary or not note:
                raise HTTPException(
                    status_code=400,
                    detail="Each observation must include 'packet_summary' and 'observation' fields.",
                )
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
                    str(obs.get("timestamp", "")).strip(),
                    str(obs.get("source_ip", "127.0.0.1")).strip(),
                    obs.get("source_port"),
                    str(obs.get("destination_ip", "127.0.0.1")).strip(),
                    obs.get("destination_port"),
                    str(obs.get("protocol", "TCP")).strip().upper(),
                    str(obs.get("display_filter", "tcp.port == 8000")).strip(),
                    summary,
                    note,
                    str(obs.get("wsl_note", "")).strip(),
                    now,
                ),
            )
        conn.execute("UPDATE assessments SET wireshark_status = 'completed' WHERE id = ?", (assessment_id,))
        refresh_assessment_status(conn, assessment_id)
        return get_assessment_detail(conn, assessment_id)


@router.delete("/evidence/wireshark/{obs_id}")
def delete_wireshark_observation(assessment_id: int, obs_id: int) -> dict:
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM wireshark_observations WHERE id = ? AND assessment_id = ?",
            (obs_id, assessment_id),
        ).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Observation not found.")
        conn.execute("DELETE FROM wireshark_observations WHERE id = ?", (obs_id,))
        remaining = conn.execute(
            "SELECT COUNT(*) FROM wireshark_observations WHERE assessment_id = ?",
            (assessment_id,),
        ).fetchone()[0]
        if remaining == 0:
            conn.execute("UPDATE assessments SET wireshark_status = 'pending' WHERE id = ?", (assessment_id,))
        refresh_assessment_status(conn, assessment_id)
        return get_assessment_detail(conn, assessment_id)
