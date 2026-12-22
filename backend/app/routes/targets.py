"""Target management routes with strict loopback-only enforcement."""

from __future__ import annotations

import sqlite3
from fastapi import APIRouter, HTTPException, status

from app.database import get_db, utc_now_iso
from app.models import TargetCreate, TargetValidateRequest
from app.security import TargetValidationError, validate_local_target

router = APIRouter(prefix="/api/targets", tags=["Targets"])


@router.get("")
def list_targets() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT t.*,
                   (SELECT COUNT(*) FROM assessments a WHERE a.target_id = t.id) AS assessment_count
            FROM targets t
            ORDER BY t.id DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/validate")
def validate_target_endpoint(payload: TargetValidateRequest) -> dict:
    try:
        validated = validate_local_target(payload.url)
        return {
            "allowed": True,
            "normalized_url": validated.url,
            "scheme": validated.scheme,
            "host": validated.host,
            "port": validated.port,
            "message": "Approved local loopback target.",
        }
    except TargetValidationError as exc:
        return {
            "allowed": False,
            "message": str(exc),
        }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_target(payload: TargetCreate) -> dict:
    try:
        validated = validate_local_target(payload.url)
    except TargetValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    now = utc_now_iso()
    try:
        with get_db() as conn:
            cur = conn.execute(
                """
                INSERT INTO targets (name, url, scheme, host, port, description, environment_note, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.name.strip(),
                    validated.url,
                    validated.scheme,
                    validated.host,
                    validated.port,
                    payload.description.strip(),
                    payload.environment_note.strip() or "Local Lab (127.0.0.1 / WSL)",
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM targets WHERE id = ?", (cur.lastrowid,)).fetchone()
            return dict(row)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A local target with URL '{validated.url}' already exists.",
        ) from exc


@router.delete("/{target_id}")
def delete_target(target_id: int) -> dict:
    with get_db() as conn:
        existing = conn.execute("SELECT id FROM targets WHERE id = ?", (target_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
        conn.execute("DELETE FROM targets WHERE id = ?", (target_id,))
    return {"message": "Target and associated assessments deleted.", "id": target_id}
