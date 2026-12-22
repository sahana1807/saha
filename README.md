# WebGuard — Web Security Assessment and Reporting Tool

A full-stack, beginner-friendly local web security assessment dashboard built with **React.js**, **Python FastAPI**, **SQLite**, and **ReportLab PDF** for the **Dvein Innovations Cyber Security Internship** project.

> **Important Scope Disclaimer:** WebGuard is strictly restricted to approved **local loopback lab targets** (`127.0.0.1`, `localhost`, `::1`). External domains, public IPs, and LAN addresses are actively refused. An open port, detected technology clue, or missing HTTP header is an **observation or review item**, not automatic proof of an exploitable vulnerability.

---

## Features & Project Modules

All 8 modules from the project specification are integrated into a single web application:

| Module | Function |
|---|---|
| **Dashboard** | KPI summary cards, HTTP header review distribution chart, lab tool availability monitor, one-click sample dataset loader, and recent assessments table. |
| **Target Management** | Register and manage approved local websites (`127.0.0.1`, `localhost`, `::1`) plus a built-in **Scope Guard Tester** demonstrating external target refusal. |
| **Network Analysis (Nmap)** | Run live local Nmap scans (`nmap -p <port> -sV -oX - <host>`) or upload `nmap.xml` evidence files with strict XML validation and raw XML viewer. |
| **Website Analysis (WhatWeb)** | Run live WhatWeb scans or upload `whatweb.json` (array or NDJSON) to inspect categorized technology clues. |
| **Traffic Analysis (Wireshark)** | Log manual Wireshark packet observations (filter `tcp.port == 8000`), document WSL loopback capture limitations, or batch-import sanitized JSON observations. |
| **Security Assessment (HTTP)** | Inspect live local HTTP headers or paste raw `curl -I` output. Evaluates 8 key security headers, computes a transparent 0–100 hygiene score, and displays actual header values with actionable recommendations. |
| **Report Generation (PDF)** | Export formatted multi-section A4 PDF reports via **ReportLab** containing metadata, tool findings, packet notes, header table, recommendations, and observation disclaimer. |
| **Assessment History (SQLite)** | Persist all targets, assessments, evidence, observations, and generated report metadata in SQLite with search, detail modal, and **side-by-side comparison** (2–4 assessments). |

---

## System Architecture

```text
Student
  └── React.js Dashboard (Vite + Tailwind CSS + Recharts)
        └── Python FastAPI Backend (REST API + Loopback Scope Guard)
              ├── Nmap / WhatWeb / HTTP Header Inspector
              ├── Wireshark Manual Evidence Logger
              ├── SQLite Database (backend/data/webguard.db)
              └── ReportLab PDF Generator (backend/data/reports/*.pdf)
```

See [docs/architecture.md](docs/architecture.md) for security controls and database schema details.

---

## Technology Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Lucide Icons, Recharts
- **Backend:** Python 3, FastAPI, Pydantic, Uvicorn
- **Database:** SQLite 3
- **Reporting:** ReportLab PDF
- **Security Tools:** Nmap, WhatWeb, Wireshark (live execution when available + validated file/manual evidence fallback)
- **Environment:** Windows + Ubuntu WSL
- **Version Control:** Git & GitHub

---

## Repository Structure

```text
webguard/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry point & optional dist serving
│   │   ├── config.py            # Paths, loopback allowlist, tool detection
│   │   ├── database.py          # SQLite schema & connection helper
│   │   ├── security.py          # Strict loopback-only target validator
│   │   ├── parsers.py           # Nmap XML, WhatWeb JSON & curl header parsers
│   │   ├── scanners.py          # Safe subprocess wrappers for local checks
│   │   ├── analyzer.py          # HTTP header audit & recommendations engine
│   │   ├── repository.py        # Shared DB read & sample evidence seeding
│   │   ├── report_generator.py  # ReportLab A4 PDF builder
│   │   └── routes/              # Modular REST API routers
│   ├── tests/
│   │   └── test_webguard.py     # Automated tests for Section 9 scenarios
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js        # REST API client
│   │   ├── components/          # Sidebar, TopBar, Badges, Modals, Toasts
│   │   └── pages/               # All 8 WebGuard application modules
│   ├── package.json
│   └── vite.config.js
├── lab/
│   ├── index.html               # Local WebGuard Lab test page
│   └── start_lab.sh             # Helper script to serve on 127.0.0.1:8000
├── sample_evidence/
│   ├── nmap.xml                 # Sanitized sample Nmap XML
│   ├── whatweb.json             # Sanitized sample WhatWeb JSON
│   ├── curl_headers.txt         # Sample `curl -I` response headers
│   ├── wireshark_observations.json # Sanitized Wireshark packet notes
│   └── invalid_nmap.xml         # Malformed XML for error-handling tests
├── docs/
│   ├── architecture.md
│   └── testing_checklist.md
├── scripts/
│   ├── setup_wsl.sh
│   └── run_dev.sh
├── Makefile
├── LICENSE
└── README.md
```

---

## Quick Start (Windows + Ubuntu WSL)

### 1. Start the Local Practice Website (Terminal 1)

```bash
bash lab/start_lab.sh 8000
```

Or follow the exact lab commands from the brief:

```bash
mkdir -p ~/webguard-lab
cd ~/webguard-lab
echo '<h1>WebGuard Lab</h1>' > index.html
python3 -m http.server 8000 --bind 127.0.0.1
```

### 2. Collect Real Lab Evidence (Optional, Terminal 2)

```bash
nmap -p 8000 -oX nmap.xml 127.0.0.1
whatweb --log-json=whatweb.json http://127.0.0.1:8000/
curl -I http://127.0.0.1:8000/
```

In Wireshark, apply display filter `tcp.port == 8000` (if WSL loopback traffic is not visible on Windows, document the limitation in the Traffic Analysis module or import `sample_evidence/wireshark_observations.json`).

### 3. Install & Run WebGuard

**One-step WSL setup:**

```bash
bash scripts/setup_wsl.sh
```

**Backend (FastAPI + SQLite + ReportLab on port `8001` so your lab site stays on `8000`):**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

**Frontend (React + Vite):**

```bash
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser! Click **Load Sample Lab Data** on the Dashboard to immediately inspect charts, evidence tables, comparison tools, and PDF generation.

---

## Live HTTPS Access & Cloud Deployment

### Option A: Permanent HTTPS URL (Render — Free Tier, Docker)

This repository includes a production [Dockerfile](Dockerfile) and [render.yaml](render.yaml) that builds the React frontend and serves both the dashboard and FastAPI backend from a single HTTPS service.

1. Push this repository to your GitHub profile.
2. Go to [render.com](https://render.com) → **New** → **Blueprint** (or **Web Service**).
3. Select your GitHub repository — Render automatically detects `render.yaml` and `Dockerfile`.
4. Click **Apply / Deploy** to get a permanent `https://<your-app>.onrender.com` URL.

### Option B: Instant Temporary HTTPS Link (Cloudflare Quick Tunnel)

To expose your running local WebGuard instance over HTTPS for a quick demo or mentor review:

```bash
# Start WebGuard single-server mode (serving frontend/dist + FastAPI on port 8001)
cd backend && uvicorn app.main:app --host 127.0.0.1 --port 8001

# In another terminal, open a temporary HTTPS tunnel
cloudflared tunnel --url http://127.0.0.1:8001
```

---

## API Documentation

With the FastAPI backend running, interactive OpenAPI / Swagger documentation is available at:

- `http://127.0.0.1:8001/docs`

Key endpoint groups:
- `GET /api/health` • `GET /api/system/environment` • `GET /api/dashboard/summary` • `POST /api/system/seed-sample`
- `GET/POST /api/targets` • `POST /api/targets/validate` • `DELETE /api/targets/{id}`
- `GET/POST /api/assessments` • `GET /api/assessments/compare?ids=1,2`
- `POST /api/assessments/{id}/run/{nmap|whatweb|http-check}`
- `POST /api/assessments/{id}/evidence/{nmap|whatweb|http-headers|wireshark|wireshark/import}`
- `POST /api/assessments/{id}/report` • `GET /api/reports` • `GET /api/reports/{id}/download`

---

## Running Tests

```bash
cd backend
python3 -m unittest discover -s tests -v
```

See [docs/testing_checklist.md](docs/testing_checklist.md) for the complete Section 9 verification matrix.

---

## Submission Checklist

- [x] Full React.js + FastAPI + SQLite + ReportLab PDF source code
- [x] Comprehensive `README.md` and architecture/testing docs
- [x] Sanitized `sample_evidence/` files (`nmap.xml`, `whatweb.json`, `curl_headers.txt`, `wireshark_observations.json`, `invalid_nmap.xml`)
- [x] Local practice lab site (`lab/index.html`, `lab/start_lab.sh`)
- [x] External target refusal verified by automated tests & UI Scope Guard Tester
- [ ] Add your own sanitized dashboard screenshots under `docs/screenshots/` before final internship submission
- [ ] Export and commit a sample generated PDF report from your live WSL lab run

---

## License

MIT License — see [LICENSE](LICENSE).
