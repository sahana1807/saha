"""Safe local-only execution wrappers for Nmap, WhatWeb, and HTTP checks."""

from __future__ import annotations

import shutil
import subprocess
import urllib.error
import urllib.request
from typing import Any

from app.security import TargetValidationError, validate_host_only, validate_local_target


class ScannerError(RuntimeError):
    """Raised when a local tool is unavailable, fails, or target service is unreachable."""


def run_live_nmap(host: str, port: int, timeout: int = 25) -> str:
    """Run Nmap strictly against an approved loopback host and single port."""
    safe_host = validate_host_only(host)
    if not (1 <= int(port) <= 65535):
        raise TargetValidationError("Port must be between 1 and 65535.")

    nmap_bin = shutil.which("nmap")
    if not nmap_bin:
        raise ScannerError(
            "Nmap is not installed in the backend environment. "
            "Run `nmap -p {port} -oX nmap.xml {host}` in Ubuntu WSL and upload nmap.xml instead.".format(
                port=port, host=safe_host
            )
        )

    cmd = [nmap_bin, "-p", str(int(port)), "-sV", "-oX", "-", safe_host]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ScannerError(f"Nmap scan timed out after {timeout}s.") from exc
    except OSError as exc:
        raise ScannerError(f"Failed to launch Nmap: {exc}") from exc

    if proc.returncode != 0 or "<nmaprun" not in (proc.stdout or ""):
        stderr_msg = (proc.stderr or proc.stdout or "Unknown error").strip()
        raise ScannerError(f"Nmap scan failed: {stderr_msg[:400]}")

    return proc.stdout


def run_live_whatweb(url: str, timeout: int = 25) -> str:
    """Run WhatWeb strictly against an approved local target URL."""
    target = validate_local_target(url)
    whatweb_bin = shutil.which("whatweb")
    if not whatweb_bin:
        raise ScannerError(
            "WhatWeb is not installed in the backend environment. "
            f"Run `whatweb --log-json=whatweb.json {target.url}` in WSL/Linux and upload whatweb.json instead."
        )

    cmd = [whatweb_bin, "--no-errors", "--log-json=-", target.url]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ScannerError(f"WhatWeb scan timed out after {timeout}s.") from exc
    except OSError as exc:
        raise ScannerError(f"Failed to launch WhatWeb: {exc}") from exc

    output = (proc.stdout or "").strip()
    if proc.returncode != 0 or not output:
        stderr_msg = (proc.stderr or "Empty output").strip()
        raise ScannerError(
            f"WhatWeb did not return technology clues for {target.url}: {stderr_msg[:400]}"
        )
    return output


class _NoExternalRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block redirects to any non-loopback host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_local_target(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_live_http_headers(url: str, timeout: int = 8) -> dict[str, Any]:
    """Fetch HTTP response headers directly from an approved local website."""
    target = validate_local_target(url)
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        _NoExternalRedirectHandler(),
    )

    def _attempt(method: str) -> dict[str, Any]:
        req = urllib.request.Request(
            target.url,
            method=method,
            headers={"User-Agent": "WebGuard/1.0 (Local Lab Assessment)"},
        )
        with opener.open(req, timeout=timeout) as resp:
            status_code = getattr(resp, "status", resp.getcode())
            reason = getattr(resp, "reason", "")
            headers = {k: v for k, v in resp.headers.items()}
            status_line = f"HTTP/1.1 {status_code} {reason}".strip()
            raw = status_line + "\n" + "\n".join(f"{k}: {v}" for k, v in headers.items())
            return {
                "status_line": status_line,
                "status_code": status_code,
                "headers": headers,
                "raw_headers": raw,
            }

    try:
        return _attempt("HEAD")
    except urllib.error.HTTPError as err:
        # Some servers reject HEAD (405) or return 404; headers are still valid evidence!
        if err.code == 405:
            try:
                return _attempt("GET")
            except urllib.error.HTTPError as get_err:
                headers = {k: v for k, v in get_err.headers.items()} if get_err.headers else {}
                status_line = f"HTTP/1.1 {get_err.code} {get_err.reason}".strip()
                raw = status_line + "\n" + "\n".join(f"{k}: {v}" for k, v in headers.items())
                return {
                    "status_line": status_line,
                    "status_code": get_err.code,
                    "headers": headers,
                    "raw_headers": raw,
                }
        headers = {k: v for k, v in err.headers.items()} if err.headers else {}
        status_line = f"HTTP/1.1 {err.code} {err.reason}".strip()
        raw = status_line + "\n" + "\n".join(f"{k}: {v}" for k, v in headers.items())
        return {
            "status_line": status_line,
            "status_code": err.code,
            "headers": headers,
            "raw_headers": raw,
        }
    except urllib.error.URLError as exc:
        raise ScannerError(
            f"Local service unavailable at {target.url}. "
            "Ensure your local test server is running (`python3 -m http.server 8000 --bind 127.0.0.1`). "
            f"Details: {exc.reason}"
        ) from exc
    except TargetValidationError:
        raise
    except Exception as exc:
        raise ScannerError(f"Failed to fetch headers from {target.url}: {exc}") from exc
