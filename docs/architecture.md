# System Architecture

WebGuard follows the layered architecture defined in the Dvein Innovations Cyber Security Internship project brief:

```text
Student
  └── React.js Dashboard (Vite + Tailwind CSS)
        └── Python FastAPI Backend (REST API + Loopback Scope Guard)
              ├── Nmap (live local scan OR uploaded nmap.xml)
              ├── WhatWeb (live local scan OR uploaded whatweb.json)
              ├── HTTP Header Inspector (live local HEAD/GET OR pasted curl -I)
              ├── Wireshark Evidence Logger (manual entry OR JSON batch import)
              ├── SQLite Database (targets, assessments, evidence, reports)
              └── ReportLab PDF Generator (downloadable A4 assessment reports)
```

## Security & Scope Controls

1. **Loopback Allowlist (`app/security.py`)**: Only `127.0.0.1`, `localhost`, and `::1` are accepted. Public IPs, private LAN ranges (`192.168.x.x`, `10.x.x.x`), external domains, embedded credentials (`user@host`), and non-HTTP schemes are rejected with HTTP `400`.
2. **Safe Subprocess Execution (`app/scanners.py`)**: Nmap and WhatWeb commands use argument lists with `shell=False` and hard timeouts, never string interpolation.
3. **No External Redirects**: Live HTTP header inspection disables system proxies and validates every redirect target against the loopback allowlist.
4. **Upload Validation (`app/parsers.py`)**: File uploads are capped at 2 MB, checked for valid UTF-8, and reject XML files containing `<!ENTITY` declarations or unexpected root tags.
5. **Observation Framing**: Every screen and PDF report clarifies that open ports, detected technology clues, and missing headers are *observations or review items*, not automatic proof of vulnerabilities.

## SQLite Schema Overview

- `targets` — approved local lab URLs
- `assessments` — assessment metadata, module statuses, and header score
- `nmap_results` — raw XML, host status, parsed ports JSON, summary
- `whatweb_results` — raw JSON, HTTP status, categorized technologies JSON
- `http_results` — status line, raw headers, structured header findings JSON, score
- `wireshark_observations` — manually recorded or imported packet observations
- `reports` — exported PDF report metadata and file path
