"""Strict local-only target validation for WebGuard.

Prevents scanning or querying any external, public, or LAN address.
Only loopback targets (127.0.0.1, localhost, ::1) are permitted.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import urlparse

from app.config import ALLOWED_LOCAL_HOSTS, ALLOWED_SCHEMES

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")


class TargetValidationError(ValueError):
    """Raised when a target URL or host is invalid or outside approved loopback scope."""


@dataclass(frozen=True)
class ValidatedTarget:
    url: str
    scheme: str
    host: str
    port: int


def _is_loopback_ip(value: str) -> bool:
    try:
        return ipaddress.ip_address(value).is_loopback
    except ValueError:
        return False


def validate_local_target(raw_url: str) -> ValidatedTarget:
    """Validate and normalize a local lab target URL.

    Raises TargetValidationError for any non-local host, external domain,
    private LAN IP, invalid scheme, userinfo trick, or invalid port.
    """
    if not raw_url or not isinstance(raw_url, str):
        raise TargetValidationError("Target URL is required.")

    candidate = raw_url.strip()
    if not candidate:
        raise TargetValidationError("Target URL cannot be empty.")

    if _CONTROL_CHAR_RE.search(candidate) or any(ch.isspace() for ch in candidate):
        raise TargetValidationError("Target URL must not contain whitespace or control characters.")

    parsed = urlparse(candidate)

    scheme = (parsed.scheme or "").lower()
    if scheme not in ALLOWED_SCHEMES:
        raise TargetValidationError(
            "Only http:// and https:// local URLs are allowed (for example: http://127.0.0.1:8000/)."
        )

    if parsed.username is not None or parsed.password is not None or "@" in (parsed.netloc or ""):
        raise TargetValidationError("Target URL must not contain embedded credentials or '@' characters.")

    hostname = (parsed.hostname or "").lower().rstrip(".")
    if not hostname:
        raise TargetValidationError("Target URL is missing a valid hostname.")

    if hostname not in ALLOWED_LOCAL_HOSTS:
        raise TargetValidationError(
            f"External or non-loopback target '{hostname}' is refused. "
            "WebGuard only permits approved local lab hosts: 127.0.0.1, localhost, or ::1."
        )

    # Extra defense: ensure localhost resolves strictly to loopback addresses if DNS resolves.
    if hostname == "localhost":
        try:
            infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
            for info in infos:
                addr = info[4][0]
                if not _is_loopback_ip(addr):
                    raise TargetValidationError(
                        f"Hostname 'localhost' resolved to non-loopback address '{addr}' and was refused."
                    )
        except socket.gaierror:
            pass
    elif not _is_loopback_ip(hostname):
        raise TargetValidationError(
            f"Target host '{hostname}' is not a valid loopback IP address."
        )

    try:
        port = parsed.port
    except ValueError as exc:
        raise TargetValidationError("Target URL contains an invalid port number.") from exc

    if port is None:
        port = 443 if scheme == "https" else 80

    if not (1 <= port <= 65535):
        raise TargetValidationError("Port must be between 1 and 65535.")

    display_host = f"[{hostname}]" if ":" in hostname else hostname
    default_port = 443 if scheme == "https" else 80
    netloc = display_host if port == default_port else f"{display_host}:{port}"

    path = parsed.path or "/"
    if not path.startswith("/"):
        path = "/" + path

    normalized = f"{scheme}://{netloc}{path}"
    return ValidatedTarget(url=normalized, scheme=scheme, host=hostname, port=port)


def validate_host_only(host: str) -> str:
    """Validate a raw IP/hostname for Nmap loopback-only checks."""
    cleaned = (host or "").strip().lower().rstrip(".")
    if cleaned not in ALLOWED_LOCAL_HOSTS:
        raise TargetValidationError(
            f"External or non-loopback host '{cleaned}' is refused. "
            "Only 127.0.0.1, localhost, or ::1 are permitted."
        )
    return cleaned
