"""System health, environment detection, dashboard summary & sample seed routes."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import detect_environment
from app.database import get_db, loads_json
from app.repository import list_assessments_summary, seed_sample_lab_data

router = APIRouter(prefix="/api", tags=["System"])


@router.get("/health")
def health_check() -> dict:
    return {"status": "ok", "service": "WebGuard API"}


@router.get("/system/environment")
def get_environment() -> dict:
    return detect_environment()


@router.get("/dashboard/summary")
def get_dashboard_summary() -> dict:
    with get_db() as conn:
        target_count = conn.execute("SELECT COUNT(*) FROM targets").fetchone()[0]
        assessment_count = conn.execute("SELECT COUNT(*) FROM assessments").fetchone()[0]
        report_count = conn.execute("SELECT COUNT(*) FROM reports").fetchone()[0]
        obs_count = conn.execute("SELECT COUNT(*) FROM wireshark_observations").fetchone()[0]
        completed_count = conn.execute(
            "SELECT COUNT(*) FROM assessments WHERE status = 'completed'"
        ).fetchone()[0]
        avg_score_row = conn.execute(
            "SELECT AVG(header_score) FROM assessments WHERE header_score IS NOT NULL"
        ).fetchone()[0]

        severity_counts = {"pass": 0, "info": 0, "low": 0, "medium": 0}
        for row in conn.execute("SELECT findings_json FROM http_results").fetchall():
            for finding in loads_json(row["findings_json"], []):
                sev = str(finding.get("severity", "info")).lower()
                if sev in severity_counts:
                    severity_counts[sev] += 1

        open_ports_count = 0
        for row in conn.execute("SELECT ports_json FROM nmap_results").fetchall():
            for port in loads_json(row["ports_json"], []):
                if port.get("state") == "open":
                    open_ports_count += 1

        tech_count = 0
        for row in conn.execute("SELECT technologies_json FROM whatweb_results").fetchall():
            tech_count += len(loads_json(row["technologies_json"], []))

        recent = list_assessments_summary(conn)[:6]

    return {
        "metrics": {
            "targets": target_count,
            "assessments": assessment_count,
            "completed_assessments": completed_count,
            "reports_generated": report_count,
            "wireshark_observations": obs_count,
            "open_ports_observed": open_ports_count,
            "technologies_detected": tech_count,
            "average_header_score": round(avg_score_row, 1) if avg_score_row is not None else None,
        },
        "header_severity_breakdown": severity_counts,
        "recent_assessments": recent,
        "environment": detect_environment(),
    }


@router.post("/system/seed-sample")
def seed_sample_data() -> dict:
    with get_db() as conn:
        ids = seed_sample_lab_data(conn)
    return {
        "message": "Sanitized sample lab target and assessment loaded successfully.",
        "detail": ids,
    }
