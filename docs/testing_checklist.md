# Testing & Verification Checklist

Aligned with Section 9 of the WebGuard project specification:

| # | Test Scenario | Expected Result | Automated Test |
|---|---|---|---|
| 1 | Approved local target (`http://127.0.0.1:8000/`) | Accepted, normalized, stored in SQLite | `test_allows_loopback_targets` |
| 2 | External / non-loopback target (`https://example.com`, `8.8.8.8`, `192.168.1.10`) | Refused with clear HTTP `400` validation message | `test_refuses_external_and_lan_targets` |
| 3 | External host passed to Nmap wrapper (`scanme.nmap.org`, `8.8.8.8`) | Refused before launching any subprocess | `test_refuses_external_host_for_nmap` |
| 4 | Valid `sample_evidence/nmap.xml` upload | Parsed into host/port table and saved to SQLite | `test_valid_nmap_xml_sample` |
| 5 | Invalid XML file (`sample_evidence/invalid_nmap.xml`, wrong root, `<!ENTITY`) | Rejected cleanly with validation error | `test_invalid_nmap_xml_rejected` |
| 6 | Valid `sample_evidence/whatweb.json` & NDJSON upload | Parsed into categorized technology cards | `test_valid_whatweb_json_sample` |
| 7 | Invalid WhatWeb JSON / missing `plugins` key | Rejected cleanly with validation error | `test_invalid_whatweb_json_rejected` |
| 8 | Sample `curl_headers.txt` parsing & header audit | 8 security header checks scored `0–100` | `test_curl_headers_and_analyzer` |
| 9 | Missing or unavailable local service (`127.0.0.1:59997`) | Returns graceful unavailable-service error | `test_unavailable_local_service_handled` |
| 10 | End-to-end SQLite sample seed & retrieval | All 4 modules marked `completed` with recommendations | `test_seed_and_retrieve_full_assessment` |
| 11 | PDF report export (ReportLab) | Valid non-empty A4 PDF downloaded & recorded in DB | Manual / API test via `POST /api/assessments/{id}/report` |

## Running the Automated Unit Suite

```bash
cd backend
python3 -m unittest discover -s tests -v
```

Or with `pytest` once backend dependencies are installed:

```bash
cd backend
pytest -v
```
