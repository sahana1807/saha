"""Automated test suite for WebGuard (covering Section 9 test scenarios)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
SAMPLE_DIR = PROJECT_ROOT / "sample_evidence"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.analyzer import analyze_http_headers, build_contextual_recommendations
from app.database import get_db, init_db
from app.parsers import parse_nmap_xml, parse_raw_http_headers, parse_whatweb_json
from app.repository import get_assessment_detail, seed_sample_lab_data
from app.scanners import ScannerError, fetch_live_http_headers
from app.security import TargetValidationError, validate_host_only, validate_local_target


class TestTargetScopeGuard(unittest.TestCase):
    def test_allows_loopback_targets(self) -> None:
        self.assertEqual(validate_local_target("http://127.0.0.1:8000/").host, "127.0.0.1")
        self.assertEqual(validate_local_target("http://localhost:8000").port, 8000)
        self.assertEqual(validate_local_target("https://[::1]:8443/app").host, "::1")

    def test_refuses_external_and_lan_targets(self) -> None:
        blocked = [
            "https://example.com",
            "http://google.com:80",
            "http://8.8.8.8/",
            "http://192.168.1.10:8000/",
            "http://10.0.0.5/",
            "http://127.0.0.1@example.com/",
            "ftp://127.0.0.1:21/",
            "http://127.0.0.1:99999/",
            "not-a-url",
        ]
        for url in blocked:
            with self.assertRaises(TargetValidationError, msg=f"Should refuse {url}"):
                validate_local_target(url)

    def test_refuses_external_host_for_nmap(self) -> None:
        self.assertEqual(validate_host_only("127.0.0.1"), "127.0.0.1")
        with self.assertRaises(TargetValidationError):
            validate_host_only("8.8.8.8")
        with self.assertRaises(TargetValidationError):
            validate_host_only("scanme.nmap.org")


class TestEvidenceParsers(unittest.TestCase):
    def test_valid_nmap_xml_sample(self) -> None:
        xml_text = (SAMPLE_DIR / "nmap.xml").read_text(encoding="utf-8")
        parsed = parse_nmap_xml(xml_text)
        self.assertEqual(parsed["host_address"], "127.0.0.1")
        self.assertEqual(parsed["host_state"], "up")
        self.assertEqual(len(parsed["ports"]), 1)
        self.assertEqual(parsed["ports"][0]["port"], 8000)
        self.assertEqual(parsed["ports"][0]["state"], "open")

    def test_invalid_nmap_xml_rejected(self) -> None:
        invalid_xml = (SAMPLE_DIR / "invalid_nmap.xml").read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            parse_nmap_xml(invalid_xml)
        with self.assertRaises(ValueError):
            parse_nmap_xml("<root><item/></root>")
        with self.assertRaises(ValueError):
            parse_nmap_xml('<!DOCTYPE foo [<!ENTITY xxe "bad">]><nmaprun/>')

    def test_valid_whatweb_json_sample(self) -> None:
        raw = (SAMPLE_DIR / "whatweb.json").read_text(encoding="utf-8")
        parsed = parse_whatweb_json(raw)
        self.assertEqual(parsed["http_status"], 200)
        names = {t["name"] for t in parsed["technologies"]}
        self.assertIn("HTTPServer", names)
        self.assertIn("Python", names)

    def test_whatweb_ndjson_supported(self) -> None:
        ndjson = json.dumps({"target": "http://127.0.0.1:8000/", "http_status": 200, "plugins": {"HTML5": {}}})
        parsed = parse_whatweb_json(ndjson)
        self.assertEqual(parsed["technologies"][0]["name"], "HTML5")

    def test_invalid_whatweb_json_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_whatweb_json("{not-valid-json")
        with self.assertRaises(ValueError):
            parse_whatweb_json('[{"target": "http://127.0.0.1:8000/"}]')

    def test_curl_headers_and_analyzer(self) -> None:
        raw = (SAMPLE_DIR / "curl_headers.txt").read_text(encoding="utf-8")
        parsed = parse_raw_http_headers(raw)
        self.assertEqual(parsed["status_code"], 200)
        self.assertIn("Server", parsed["headers"])
        analysis = analyze_http_headers(parsed["headers"], scheme="http")
        self.assertGreaterEqual(analysis["score"], 0)
        self.assertLessEqual(analysis["score"], 100)
        self.assertEqual(len(analysis["findings"]), 8)

    def test_unavailable_local_service_handled(self) -> None:
        # Port 59997 is expected to have no local server listening.
        with self.assertRaises(ScannerError):
            fetch_live_http_headers("http://127.0.0.1:59997/", timeout=2)


class TestSQLiteWorkflow(unittest.TestCase):
    def test_seed_and_retrieve_full_assessment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test_webguard.db"
            init_db(db_path)
            with get_db(db_path) as conn:
                ids = seed_sample_lab_data(conn)
                detail = get_assessment_detail(conn, ids["assessment_id"])
            self.assertIsNotNone(detail)
            self.assertEqual(detail["status"], "completed")
            self.assertEqual(detail["target"]["url"], "http://127.0.0.1:8000/")
            self.assertEqual(len(detail["wireshark_observations"]), 3)
            self.assertGreater(len(detail["recommendations"]), 0)
            recs = build_contextual_recommendations(
                detail["nmap_result"],
                detail["whatweb_result"],
                detail["http_result"],
                detail["wireshark_observations"],
            )
            self.assertGreater(len(recs), 0)


if __name__ == "__main__":
    unittest.main()
