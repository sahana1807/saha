"""Configuration and environment detection for WebGuard."""

from __future__ import annotations

import os
import platform
import shutil
from pathlib import Path

APP_NAME = "WebGuard"
APP_SUBTITLE = "Web Security Assessment and Reporting Tool"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = Path(os.getenv("WEBGUARD_DATA_DIR", BASE_DIR / "data"))
REPORTS_DIR = DATA_DIR / "reports"
DB_PATH = Path(os.getenv("WEBGUARD_DB_PATH", DATA_DIR / "webguard.db"))
SAMPLE_EVIDENCE_DIR = PROJECT_ROOT / "sample_evidence"

# Strictly approved loopback hosts only (Section 2 & Section 9 of project spec).
ALLOWED_LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
ALLOWED_SCHEMES = frozenset({"http", "https"})

# Upload safety limit: 2 MB max per evidence file
MAX_EVIDENCE_BYTES = 2 * 1024 * 1024

CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]


def ensure_directories() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def detect_environment() -> dict:
    """Detect OS / WSL context and locally installed CLI security tools."""
    is_wsl = False
    try:
        release = platform.release().lower()
        is_wsl = "microsoft" in release or "wsl" in release
    except Exception:
        is_wsl = False

    tools = {
        "nmap": {
            "available": shutil.which("nmap") is not None,
            "path": shutil.which("nmap"),
            "fallback": "Import nmap.xml generated via `nmap -p 8000 -oX nmap.xml 127.0.0.1`",
        },
        "whatweb": {
            "available": shutil.which("whatweb") is not None,
            "path": shutil.which("whatweb"),
            "fallback": "Import whatweb.json generated via `whatweb --log-json=whatweb.json http://127.0.0.1:8000/`",
        },
        "curl": {
            "available": shutil.which("curl") is not None,
            "path": shutil.which("curl"),
            "fallback": "Live HTTP check uses Python stdlib urllib, or paste `curl -I` output manually.",
        },
        "tshark": {
            "available": shutil.which("tshark") is not None,
            "path": shutil.which("tshark"),
            "fallback": "Record Wireshark packet observations manually (filter: `tcp.port == 8000`).",
        },
    }

    return {
        "app_name": APP_NAME,
        "version": APP_VERSION,
        "os": platform.system(),
        "os_release": platform.release(),
        "python_version": platform.python_version(),
        "is_wsl": is_wsl,
        "allowed_hosts": sorted(ALLOWED_LOCAL_HOSTS),
        "tools": tools,
    }
