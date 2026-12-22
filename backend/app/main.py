"""FastAPI application entry point for WebGuard."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import APP_NAME, APP_SUBTITLE, APP_VERSION, CORS_ORIGINS, PROJECT_ROOT
from app.database import init_db
from app.routes import assessments, evidence, reports, system, targets


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=APP_NAME,
    description=(
        f"{APP_SUBTITLE}. Strictly scoped to approved local loopback targets "
        "(127.0.0.1, localhost, ::1) with Nmap, WhatWeb, Wireshark, HTTP header "
        "inspection, SQLite history, and ReportLab PDF reporting."
    ),
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(targets.router)
app.include_router(assessments.router)
app.include_router(evidence.router)
app.include_router(reports.router)

# Optional single-server mode: if the React frontend is built into frontend/dist, serve it directly.
_dist_dir = Path(PROJECT_ROOT) / "frontend" / "dist"
if _dist_dir.exists() and (_dist_dir / "index.html").exists():
    app.mount("/", StaticFiles(directory=str(_dist_dir), html=True), name="frontend")
