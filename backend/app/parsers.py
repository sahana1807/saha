"""Parsers for Nmap XML, WhatWeb JSON, and raw HTTP headers (curl -I)."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from typing import Any

# Simple defense against XML entity expansion / DTD injection in uploaded files.
_UNSAFE_XML_RE = re.compile(r"<!\s*ENTITY", re.IGNORECASE)


def parse_nmap_xml(xml_content: str) -> dict[str, Any]:
    """Parse and validate Nmap XML output generated with `-oX`."""
    if not xml_content or not xml_content.strip():
        raise ValueError("Nmap XML file is empty.")

    if _UNSAFE_XML_RE.search(xml_content):
        raise ValueError("Unsafe XML entity declaration detected and rejected.")

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid Nmap XML format: {exc}") from exc

    if root.tag != "nmaprun":
        raise ValueError(
            f"Unexpected XML root element '<{root.tag}>'. Expected '<nmaprun>' from Nmap -oX output."
        )

    scan_args = root.attrib.get("args", "")
    host_address = ""
    host_state = "unknown"
    hostnames: list[str] = []
    ports: list[dict[str, Any]] = []

    hosts = root.findall("host")
    if hosts:
        host = hosts[0]
        status_el = host.find("status")
        if status_el is not None:
            host_state = status_el.attrib.get("state", "unknown")

        addr_el = host.find("address")
        if addr_el is not None:
            host_address = addr_el.attrib.get("addr", "")

        for hn in host.findall("./hostnames/hostname"):
            name = hn.attrib.get("name")
            if name:
                hostnames.append(name)

        for port_el in host.findall("./ports/port"):
            state_el = port_el.find("state")
            service_el = port_el.find("service")
            port_id_raw = port_el.attrib.get("portid", "")
            try:
                port_id = int(port_id_raw)
            except ValueError:
                port_id = port_id_raw

            ports.append(
                {
                    "port": port_id,
                    "protocol": port_el.attrib.get("protocol", "tcp"),
                    "state": state_el.attrib.get("state", "unknown") if state_el is not None else "unknown",
                    "reason": state_el.attrib.get("reason", "") if state_el is not None else "",
                    "service": service_el.attrib.get("name", "unknown") if service_el is not None else "unknown",
                    "product": service_el.attrib.get("product", "") if service_el is not None else "",
                    "version": service_el.attrib.get("version", "") if service_el is not None else "",
                    "extrainfo": service_el.attrib.get("extrainfo", "") if service_el is not None else "",
                }
            )

    open_ports = [p for p in ports if p["state"] == "open"]
    if not hosts:
        summary = "Nmap completed, but no host entries were present in the XML output."
    elif open_ports:
        listed = ", ".join(f"{p['port']}/{p['protocol']} ({p['service']})" for p in open_ports)
        summary = f"Host {host_address or 'unknown'} is {host_state}. Open port(s) observed: {listed}."
    elif ports:
        listed = ", ".join(f"{p['port']}/{p['protocol']} ({p['state']})" for p in ports)
        summary = f"Host {host_address or 'unknown'} is {host_state}. No open ports found: {listed}."
    else:
        summary = f"Host {host_address or 'unknown'} is {host_state}. No port entries recorded."

    return {
        "scan_args": scan_args,
        "host_address": host_address,
        "host_state": host_state,
        "hostnames": hostnames,
        "ports": ports,
        "summary": summary,
    }


def _extract_whatweb_records(json_content: str) -> list[dict[str, Any]]:
    text = json_content.strip()
    if not text:
        raise ValueError("WhatWeb JSON file is empty.")

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # Support WhatWeb NDJSON (one JSON object per line).
        records: list[dict[str, Any]] = []
        for idx, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                item = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid WhatWeb JSON on line {idx}: {exc.msg}") from exc
            if not isinstance(item, dict):
                raise ValueError("Each WhatWeb JSON entry must be an object.")
            records.append(item)
        if not records:
            raise ValueError("WhatWeb JSON file contained no valid records.")
        return records

    if isinstance(parsed, list):
        if not parsed:
            raise ValueError("WhatWeb JSON array is empty.")
        if not all(isinstance(item, dict) for item in parsed):
            raise ValueError("Every element in the WhatWeb JSON array must be an object.")
        return parsed
    if isinstance(parsed, dict):
        return [parsed]
    raise ValueError("Invalid WhatWeb JSON structure. Expected an array or object.")


def parse_whatweb_json(json_content: str) -> dict[str, Any]:
    """Parse and validate WhatWeb `--log-json` output."""
    records = _extract_whatweb_records(json_content)
    primary = records[0]

    plugins = primary.get("plugins")
    if plugins is None or not isinstance(plugins, dict):
        raise ValueError(
            "Invalid WhatWeb JSON: missing 'plugins' dictionary. "
            "Generate evidence using `whatweb --log-json=whatweb.json http://127.0.0.1:8000/`."
        )

    http_status = primary.get("http_status")
    target = primary.get("target", "")

    technologies: list[dict[str, Any]] = []
    for name, info in sorted(plugins.items(), key=lambda kv: kv[0].lower()):
        if not isinstance(info, dict):
            continue
        versions = info.get("version") or []
        strings = info.get("string") or []
        modules = info.get("module") or []
        if isinstance(versions, str):
            versions = [versions]
        if isinstance(strings, str):
            strings = [strings]
        if isinstance(modules, str):
            modules = [modules]

        details_parts: list[str] = []
        if versions:
            details_parts.append(f"version: {', '.join(str(v) for v in versions)}")
        if strings:
            details_parts.append(", ".join(str(s) for s in strings))
        if modules:
            details_parts.append(f"module: {', '.join(str(m) for m in modules)}")

        technologies.append(
            {
                "name": name,
                "version": ", ".join(str(v) for v in versions) if versions else "",
                "values": [str(s) for s in strings],
                "details": " | ".join(details_parts) if details_parts else "Detected",
                "category": _categorize_plugin(name),
            }
        )

    tech_names = [t["name"] for t in technologies if t["name"] not in {"Country", "IP"}]
    if tech_names:
        summary = (
            f"WhatWeb observed {len(technologies)} clue(s) (HTTP {http_status or 'N/A'}): "
            + ", ".join(tech_names[:8])
            + ("..." if len(tech_names) > 8 else ".")
        )
    else:
        summary = f"WhatWeb completed (HTTP {http_status or 'N/A'}) with {len(technologies)} metadata clue(s)."

    return {
        "target": target,
        "http_status": int(http_status) if isinstance(http_status, (int, float)) else None,
        "technologies": technologies,
        "summary": summary,
    }


def _categorize_plugin(name: str) -> str:
    lower = name.lower()
    if lower in {"httpserver", "apache", "nginx", "iis", "lighttpd", "caddy", "gunicorn", "uvicorn"}:
        return "Web Server"
    if lower in {"python", "php", "ruby", "node.js", "asp_net", "java", "django", "flask", "fastapi"}:
        return "Runtime / Framework"
    if lower in {"html5", "jquery", "react", "vue", "angular", "bootstrap", "title", "meta"}:
        return "Frontend / Markup"
    if lower in {"ip", "country", "cookies", "x-frame-options", "strict-transport-security"}:
        return "Network / Header"
    return "Technology Clue"


def parse_raw_http_headers(raw_text: str) -> dict[str, Any]:
    """Parse raw HTTP response headers (e.g., output of `curl -I`)."""
    if not raw_text or not raw_text.strip():
        raise ValueError("HTTP header input is empty.")

    lines = [line.rstrip("\r") for line in raw_text.strip().splitlines() if line.strip()]
    if not lines:
        raise ValueError("No valid header lines found.")

    status_line = ""
    status_code: int | None = None
    headers: dict[str, str] = {}

    for idx, line in enumerate(lines):
        if line.upper().startswith("HTTP/") and idx == 0:
            status_line = line.strip()
            match = re.search(r"HTTP/\d(?:\.\d)?\s+(\d{3})", status_line, re.IGNORECASE)
            if match:
                status_code = int(match.group(1))
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            header_name = key.strip()
            if header_name:
                headers[header_name] = val.strip()

    if not status_line and not headers:
        raise ValueError(
            "Could not parse HTTP headers. Paste output formatted like `curl -I http://127.0.0.1:8000/`."
        )

    return {
        "status_line": status_line or "HTTP Response (status line omitted)",
        "status_code": status_code,
        "headers": headers,
        "raw_headers": raw_text.strip(),
    }
