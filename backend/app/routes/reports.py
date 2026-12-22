"""ReportLab PDF generation and download routes."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import REPORTS_DIR, ensure_directories
from app.database import get_db, utc_now_iso
from app.report_generator import generate_assessment_pdf
from app.repository import get_assessment_detail

router = APIRouter(prefix="/api", tags=["Reports"])


@router.get("/reports")
def list_reports() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT r.id, r.assessment_id, r.filename, r.file_size, r.generated_at,
                   a.title AS assessment_title, t.url AS target_url, a.header_score
            FROM reports r
            JOIN assessments a ON a.id = r.assessment_id
            JOIN targets t ON t.id = a.target_id
            ORDER BY r.id DESC
            """
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/assessments/{assessment_id}/report")
def create_pdf_report(assessment_id: int) -> dict:
    ensure_directories()
    with get_db() as conn:
        detail = get_assessment_detail(conn, assessment_id)
        if not detail:
            raise HTTPException(status_code=404, detail="Assessment not found.")

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        filename = f"webguard_assessment_{assessment_id}_{stamp}.pdf"
        out_path = REPORTS_DIR / filename

        generate_assessment_pdf(detail, out_path)
        file_size = out_path.stat().st_size
        now = utc_now_iso()

        cur = conn.execute(
            """
            INSERT INTO reports (assessment_id, filename, file_path, file_size, generated_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (assessment_id, filename, str(out_path), file_size, now),
        )
        report_id = cur.lastrowid

    return {
        "id": report_id,
        "assessment_id": assessment_id,
        "filename": filename,
        "file_size": file_size,
        "generated_at": now,
        "download_url": f"/api/reports/{report_id}/download",
    }


@router.get("/reports/{report_id}/download")
def download_pdf_report(report_id: int) -> FileResponse:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Report record not found.")

    path = Path(row["file_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="PDF file is missing on disk. Please regenerate it.")

    return FileResponse(
        path=str(path),
        media_type="application/pdf",
        filename=row["filename"],
    )


@router.delete("/reports/{report_id}")
def delete_report(report_id: int) -> dict:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Report not found.")
        path = Path(row["file_path"])
        conn.execute("DELETE FROM reports WHERE id = ?", (report_id,))

    if path.exists():
        try:
            path.unlink()
        except OSError:
            pass
    return {"message": "Report deleted.", "id": report_id}
