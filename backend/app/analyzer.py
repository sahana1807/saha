"""Security header evaluation and evidence-based recommendation engine.

Reminder (Section 10): An open port, detected technology, or missing header is an
observation or review item, not automatic proof of an exploitable vulnerability.
"""

from __future__ import annotations

from typing import Any


def _lookup_header(headers: dict[str, str], target_name: str) -> tuple[str | None, str | None]:
    target_lower = target_name.lower()
    for key, val in headers.items():
        if key.lower() == target_lower:
            return key, val
    return None, None


def analyze_http_headers(headers: dict[str, str], scheme: str = "http") -> dict[str, Any]:
    """Evaluate common HTTP response security headers and compute a hygiene score."""
    findings: list[dict[str, str]] = []
    score = 100

    # 1. Content-Security-Policy
    _, csp = _lookup_header(headers, "Content-Security-Policy")
    if csp:
        findings.append(
            {
                "header": "Content-Security-Policy",
                "status": "present",
                "severity": "pass",
                "actual_value": csp,
                "observation": "CSP header is configured to restrict allowed resource origins.",
                "recommendation": "Review policy directives periodically to avoid unsafe-inline or overly broad wildcards.",
            }
        )
    else:
        score -= 20
        findings.append(
            {
                "header": "Content-Security-Policy",
                "status": "missing",
                "severity": "medium",
                "actual_value": "Not Present",
                "observation": "No Content-Security-Policy header was returned (review item).",
                "recommendation": "Define a starter policy such as: default-src 'self'; object-src 'none'; frame-ancestors 'none'.",
            }
        )

    # 2. X-Frame-Options
    _, xfo = _lookup_header(headers, "X-Frame-Options")
    if xfo:
        good = xfo.strip().upper() in {"DENY", "SAMEORIGIN"}
        if not good:
            score -= 8
        findings.append(
            {
                "header": "X-Frame-Options",
                "status": "present" if good else "weak",
                "severity": "pass" if good else "low",
                "actual_value": xfo,
                "observation": "Clickjacking protection header is present." if good else "Non-standard X-Frame-Options value observed.",
                "recommendation": "Use DENY or SAMEORIGIN (or CSP frame-ancestors) to limit framing.",
            }
        )
    else:
        score -= 15
        findings.append(
            {
                "header": "X-Frame-Options",
                "status": "missing",
                "severity": "medium",
                "actual_value": "Not Present",
                "observation": "Missing X-Frame-Options header; framing behavior is unrestricted by this header.",
                "recommendation": "Set X-Frame-Options: DENY (or SAMEORIGIN if framing is required) for defense-in-depth.",
            }
        )

    # 3. X-Content-Type-Options
    _, xcto = _lookup_header(headers, "X-Content-Type-Options")
    if xcto and xcto.strip().lower() == "nosniff":
        findings.append(
            {
                "header": "X-Content-Type-Options",
                "status": "present",
                "severity": "pass",
                "actual_value": xcto,
                "observation": "Browser MIME-sniffing protection is enabled with 'nosniff'.",
                "recommendation": "Maintain this header across static and dynamic responses.",
            }
        )
    else:
        score -= 15
        findings.append(
            {
                "header": "X-Content-Type-Options",
                "status": "missing" if not xcto else "weak",
                "severity": "medium",
                "actual_value": xcto or "Not Present",
                "observation": "MIME-sniffing protection header is missing or not set to 'nosniff'.",
                "recommendation": "Add header: X-Content-Type-Options: nosniff.",
            }
        )

    # 4. Strict-Transport-Security (contextual to HTTP vs HTTPS)
    _, hsts = _lookup_header(headers, "Strict-Transport-Security")
    if hsts:
        findings.append(
            {
                "header": "Strict-Transport-Security",
                "status": "present",
                "severity": "pass",
                "actual_value": hsts,
                "observation": "HSTS instructs browsers to enforce HTTPS connections.",
                "recommendation": "Verify max-age is adequate when deploying over TLS.",
            }
        )
    elif scheme.lower() == "https":
        score -= 15
        findings.append(
            {
                "header": "Strict-Transport-Security",
                "status": "missing",
                "severity": "medium",
                "actual_value": "Not Present",
                "observation": "HTTPS service does not advertise HSTS.",
                "recommendation": "Enable Strict-Transport-Security: max-age=31536000; includeSubDomains on production HTTPS.",
            }
        )
    else:
        score -= 10
        findings.append(
            {
                "header": "Strict-Transport-Security",
                "status": "info",
                "severity": "info",
                "actual_value": "Not Present (HTTP Lab)",
                "observation": "Target uses plaintext HTTP (common in local labs). HSTS only applies to HTTPS.",
                "recommendation": "Use HTTPS and enable HSTS before exposing any web service outside an isolated local lab.",
            }
        )

    # 5. Referrer-Policy
    _, rp = _lookup_header(headers, "Referrer-Policy")
    if rp:
        findings.append(
            {
                "header": "Referrer-Policy",
                "status": "present",
                "severity": "pass",
                "actual_value": rp,
                "observation": "Referrer-Policy header controls referrer metadata sent on navigation.",
                "recommendation": "Prefer 'strict-origin-when-cross-origin' or 'no-referrer' as appropriate.",
            }
        )
    else:
        score -= 10
        findings.append(
            {
                "header": "Referrer-Policy",
                "status": "missing",
                "severity": "low",
                "actual_value": "Not Present",
                "observation": "No explicit Referrer-Policy header was returned.",
                "recommendation": "Add Referrer-Policy: strict-origin-when-cross-origin.",
            }
        )

    # 6. Permissions-Policy
    _, pp = _lookup_header(headers, "Permissions-Policy")
    if pp:
        findings.append(
            {
                "header": "Permissions-Policy",
                "status": "present",
                "severity": "pass",
                "actual_value": pp,
                "observation": "Permissions-Policy explicitly restricts browser feature access.",
                "recommendation": "Keep unneeded features disabled (camera, microphone, geolocation).",
            }
        )
    else:
        score -= 10
        findings.append(
            {
                "header": "Permissions-Policy",
                "status": "missing",
                "severity": "info",
                "actual_value": "Not Present",
                "observation": "Permissions-Policy header is absent (low-priority review item for simple static sites).",
                "recommendation": "Consider adding Permissions-Policy: geolocation=(), microphone=(), camera=().",
            }
        )

    # 7. Server banner exposure
    _, server = _lookup_header(headers, "Server")
    if server:
        has_version = any(ch.isdigit() for ch in server)
        if has_version:
            score -= 10
        findings.append(
            {
                "header": "Server",
                "status": "exposed" if has_version else "present",
                "severity": "low" if has_version else "info",
                "actual_value": server,
                "observation": (
                    f"Server header discloses implementation details ('{server}')."
                    if has_version
                    else f"Server header is present ('{server}') without detailed version numbers."
                ),
                "recommendation": "Suppress or minimize version details in production reverse proxies (not a standalone vulnerability).",
            }
        )
    else:
        findings.append(
            {
                "header": "Server",
                "status": "hidden",
                "severity": "pass",
                "actual_value": "Not Disclosed",
                "observation": "Server banner header is omitted or suppressed.",
                "recommendation": "Good hygiene; continue avoiding unnecessary banner disclosure.",
            }
        )

    # 8. X-Powered-By exposure
    _, xpb = _lookup_header(headers, "X-Powered-By")
    if xpb:
        score -= 10
        findings.append(
            {
                "header": "X-Powered-By",
                "status": "exposed",
                "severity": "low",
                "actual_value": xpb,
                "observation": f"X-Powered-By discloses backend technology ('{xpb}').",
                "recommendation": "Remove or disable X-Powered-By in production application server configuration.",
            }
        )
    else:
        findings.append(
            {
                "header": "X-Powered-By",
                "status": "hidden",
                "severity": "pass",
                "actual_value": "Not Disclosed",
                "observation": "X-Powered-By header is not exposed.",
                "recommendation": "Good practice; avoid leaking framework details in headers.",
            }
        )

    score = max(0, min(100, score))
    review_count = sum(1 for f in findings if f["severity"] in {"medium", "low"})
    pass_count = sum(1 for f in findings if f["severity"] == "pass")

    summary = (
        f"Header hygiene score: {score}/100. "
        f"{pass_count} check(s) passed, {review_count} review item(s) flagged."
    )

    return {
        "score": score,
        "findings": findings,
        "summary": summary,
    }


def build_contextual_recommendations(
    nmap_result: dict[str, Any] | None,
    whatweb_result: dict[str, Any] | None,
    http_result: dict[str, Any] | None,
    wireshark_obs: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Aggregate evidence-based recommendations across all completed modules."""
    recs: list[dict[str, str]] = []

    if nmap_result:
        open_ports = [p for p in nmap_result.get("ports", []) if p.get("state") == "open"]
        for p in open_ports:
            port_num = p.get("port")
            service = p.get("service", "unknown")
            recs.append(
                {
                    "source": "Nmap",
                    "priority": "Info",
                    "item": f"Open port {port_num}/{p.get('protocol', 'tcp')} ({service})",
                    "recommendation": (
                        "Verify this local service is intentional and bound strictly to 127.0.0.1 "
                        "rather than 0.0.0.0 during lab practice."
                    ),
                }
            )

    if whatweb_result:
        for tech in whatweb_result.get("technologies", []):
            name = tech.get("name", "")
            if name.lower() in {"httpserver", "python"} and "simplehttp" in str(tech.get("details", "")).lower():
                recs.append(
                    {
                        "source": "WhatWeb",
                        "priority": "Low",
                        "item": f"Development server detected ({tech.get('details')})",
                        "recommendation": (
                            "Python's built-in http.server is intended only for local lab demos. "
                            "Use a hardened web server or reverse proxy for any shared environment."
                        ),
                    }
                )
                break

    if http_result:
        for f in http_result.get("findings", []):
            if f.get("severity") in {"medium", "low"}:
                recs.append(
                    {
                        "source": "HTTP Headers",
                        "priority": f["severity"].capitalize(),
                        "item": f"{f['header']}: {f['actual_value']}",
                        "recommendation": f["recommendation"],
                    }
                )

    if wireshark_obs:
        has_plaintext_http = any(str(o.get("protocol", "")).upper() == "HTTP" for o in wireshark_obs)
        if has_plaintext_http:
            recs.append(
                {
                    "source": "Wireshark",
                    "priority": "Info",
                    "item": "Plaintext HTTP traffic observed on local capture",
                    "recommendation": (
                        "Plaintext HTTP is expected for an isolated local lab server, "
                        "but TLS/HTTPS should be used to protect data in transit in real deployments."
                    ),
                }
            )

    return recs
