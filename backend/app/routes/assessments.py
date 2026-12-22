"""Assessment CRUD, comparison, and live local scanning routes."""

from __future__ import annotations

import json
from fastapi import APIRouter, HTTPException, Query, status

from app.analyzer import analyze_http_headers
from app.database import get_db, refresh_assessment_status, utc_now_iso
from app.models import AssessmentCreate, AssessmentUpdate
from app.parsers import parse_nmap_xml, parse_whatweb_json
from app.repository import get_assessment_detail, list_assessments_summary
from app.scanners import (
    ScannerError,
    fetch_live_http_headers,
    run_live_nmap,
    run_live_whatweb,
)
from app.security import TargetValidationError

router = APIRouter(prefix="/api/assessments", tags=["Assessments"])


@router.get("")
def list_assessments() -> list[dict]:
    with get_db() as conn:
        return list_assessments_summary(conn)


@router.get("/compare")
def compare_assessments(
    ids: str = Query(..., description="Comma-separated assessment IDs, e.g. 1,2"),
) -> dict:
    try:
        parsed_ids = [int(x.strip()) for x in ids.split(",") if x.strip()]
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Assessment IDs must be integers.") from exc

    if len(parsed_ids) < 2 or len(parsed_ids) > 4:
        raise HTTPException(status_code=400, detail="Select between 2 and 4 assessments to compare.")

    with get_db() as conn:
        results = []
        for aid in parsed_ids:
            detail = get_assessment_detail(conn, aid)
            if not detail:
                raise HTTPException(status_code=404, detail=f"Assessment #{aid} not found.")
            results.append(detail)
    return {"assessments": results}


@router.get("/{assessment_id}")
def get_assessment(assessment_id: int) -> dict:
    with get_db() as conn:
        detail = get_assessment_detail(conn, assessment_id)
        if not detail:
            raise HTTPException(status_code=404, detail="Assessment not found.")
        return detail


@router.post("", status_code=status.HTTP_201_CREATED)
def create_assessment(payload: AssessmentCreate) -> dict:
    now = utc_now_iso()
    with get_db() as conn:
        target = conn.execute("SELECT id FROM targets WHERE id = ?", (payload.target_id,)).fetchone()
        if not target:
            raise HTTPException(status_code=404, detail="Selected local target was not found.")
        cur = conn.execute(
            """
            INSERT INTO assessments (target_id, title, assessor_name, status, overall_note, created_at, updated_at)
            VALUES (?, ?, ?, 'in_progress', ?, ?, ?)
            """,
            (
                payload.target_id,
                payload.title.strip(),
                payload.assessor_name.strip() or "Student Researcher",
                payload.overall_note.strip(),
                now,
                now,
            ),
        )
        return get_assessment_detail(conn, cur.lastrowid)


@router.patch("/{assessment_id}")
def update_assessment(assessment_id: int, payload: AssessmentUpdate) -> dict:
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Assessment not found.")
        title = payload.title.strip() if payload.title is not None else existing["title"]
        assessor = payload.assessor_name.strip() if payload.assessor_name is not None else existing["assessor_name"]
        note = payload.overall_note.strip() if payload.overall_note is not None else existing["overall_note"]
        conn.execute(
            "UPDATE assessments SET title = ?, assessor_name = ?, overall_note = ?, updated_at = ? WHERE id = ?",
            (title, assessor, note, utc_now_iso(), assessment_id),
        )
        return get_assessment_detail(conn, assessment_id)


@router.delete("/{assessment_id}")
def delete_assessment(assessment_id: int) -> dict:
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Assessment not found.")
        conn.execute("DELETE FROM assessments WHERE id = ?", (assessment_id,))
    return {"message": "Assessment deleted.", "id": assessment_id}


@router.post("/{assessment_id}/run/nmap")
def execute_nmap_scan(assessment_id: int) -> dict:
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT a.id, t.host, t.port
            FROM assessments a JOIN targets t ON t.id = a.target_id
            WHERE a.id = ?
            """,
            (assessment_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        try:
            raw_xml = run_live_nmap(row["host"], row["port"])
            parsed = parse_nmap_xml(raw_xml)
        except TargetValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (ScannerError, ValueError) as exc:
            conn.execute(
                "UPDATE assessments SET nmap_status = 'error', updated_at = ? WHERE id = ?",
                (utc_now_iso(), assessment_id),
            )
            refresh_assessment_status(conn, assessment_id)
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO nmap_results (assessment_id, source, raw_xml, scan_args, host_address, host_state, ports_json, summary, created_at)
            VALUES (?, 'Live Local Nmap Scan', ?, ?, ?, ?, ?, ?, ?)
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


@router.post("/{assessment_id}/run/whatweb")
def execute_whatweb_scan(assessment_id: int) -> dict:
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT a.id, t.url
            FROM assessments a JOIN targets t ON t.id = a.target_id
            WHERE a.id = ?
            """,
            (assessment_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        try:
            raw_json = run_live_whatweb(row["url"])
            parsed = parse_whatweb_json(raw_json)
        except TargetValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except (ScannerError, ValueError) as exc:
            conn.execute(
                "UPDATE assessments SET whatweb_status = 'error', updated_at = ? WHERE id = ?",
                (utc_now_iso(), assessment_id),
            )
            refresh_assessment_status(conn, assessment_id)
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO whatweb_results (assessment_id, source, raw_json, http_status, technologies_json, summary, created_at)
            VALUES (?, 'Live Local WhatWeb Scan', ?, ?, ?, ?, ?)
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


@router.post("/{assessment_id}/run/http-check")
def execute_http_check(assessment_id: int) -> dict:
    with get_db() as conn:
        row = conn.execute(
            """
            SELECT a.id, t.url, t.scheme
            FROM assessments a JOIN targets t ON t.id = a.target_id
            WHERE a.id = ?
            """,
            (assessment_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        try:
            fetched = fetch_live_http_headers(row["url"])
            analysis = analyze_http_headers(fetched["headers"], scheme=row["scheme"])
        except TargetValidationError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except ScannerError as exc:
            conn.execute(
                "UPDATE assessments SET http_status = 'error', updated_at = ? WHERE id = ?",
                (utc_now_iso(), assessment_id),
            )
            refresh_assessment_status(conn, assessment_id)
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        now = utc_now_iso()
        conn.execute(
            """
            INSERT INTO http_results (assessment_id, source, status_line, status_code, headers_json, findings_json, raw_headers, score, summary, created_at)
            VALUES (?, 'Live Local HTTP Inspection', ?, ?, ?, ?, ?, ?, ?, ?)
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
                fetched["status_line"],
                fetched["status_code"],
                json.dumps(fetched["headers"]),
                json.dumps(analysis["findings"]),
                fetched["raw_headers"],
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
