"""Redaction helpers for SmartHQ identifiers, URLs, and logs."""

import logging
import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REDACTED = "**REDACTED**"
_URL_PATTERN = re.compile(r"(https?|wss?)://[^\s'\"<>]+", re.IGNORECASE)
_APPLIANCE_PATH_PATTERN = re.compile(r"(/appliance/)([0-9A-Fa-f:]{6,})(/|$)")
_SECRET_KEYS = frozenset({
    "access_token",
    "refresh_token",
    "id_token",
    "password",
    "authorization",
    "csrf",
    "_csrf",
})
_IDENTIFIER_KEYS = frozenset({
    "applianceid",
    "userid",
    "jid",
    "mac_addr",
    "mac",
    "serial",
    "serial_number",
    "serialnumber",
})
_SERIAL_ERD_CODE = "0X0002"


def redact_identifier(value: str | None, visible_chars: int = 4) -> str | None:
    """Partially redact a MAC address or serial number, keeping the trailing characters."""
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if visible_chars <= 0 or len(cleaned) <= visible_chars:
        return "****"
    return f"****{cleaned[-visible_chars:]}"


def redact_url(url: str) -> str:
    """Mask query parameter values in a URL while preserving host, path, and keys."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return REDACTED
    if not parts.query:
        return url
    redacted_params = [(k, REDACTED) for k, _ in parse_qsl(parts.query, keep_blank_values=True)]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(redacted_params), parts.fragment))


def redact_urls_in_text(text: str) -> str:
    """Mask query parameter values in any HTTP(S)/WS(S) URLs embedded in text."""
    return _URL_PATTERN.sub(lambda m: redact_url(m.group(0)), text)


def _redact_appliance_path(text: str) -> str:
    """Mask appliance MAC addresses embedded in `/appliance/<mac>/...` paths."""
    return _APPLIANCE_PATH_PATTERN.sub(
        lambda m: f"{m.group(1)}{redact_identifier(m.group(2))}{m.group(3)}",
        text,
    )


def redact_payload(data: Any) -> Any:
    """Return a copy of a dict/list payload with tokens, URLs, and identifiers redacted."""
    if isinstance(data, dict):
        is_serial_erd = str(data.get("erd", "")).upper() == _SERIAL_ERD_CODE
        redacted: dict[Any, Any] = {}
        for key, value in data.items():
            key_lower = str(key).lower()
            if key_lower in _SECRET_KEYS:
                redacted[key] = REDACTED
            elif key_lower == "endpoint" and isinstance(value, str):
                redacted[key] = redact_url(value)
            elif key_lower in _IDENTIFIER_KEYS or (is_serial_erd and key_lower == "value"):
                redacted[key] = redact_identifier(value) if isinstance(value, str) else REDACTED
            else:
                redacted[key] = redact_payload(value)
        return redacted
    if isinstance(data, list):
        return [redact_payload(item) for item in data]
    if isinstance(data, str):
        text = redact_urls_in_text(data) if "://" in data else data
        return _redact_appliance_path(text) if "/appliance/" in text else text
    return data


class UrlRedactingFilter(logging.Filter):
    """Logging filter that masks query-string secrets in logged URLs."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str) and ("://" in record.msg or "?" in record.msg):
            record.msg = redact_urls_in_text(record.msg)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_urls_in_text(arg) if isinstance(arg, str) and "://" in arg else arg
                    for arg in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_urls_in_text(v) if isinstance(v, str) and "://" in v else v
                    for k, v in record.args.items()
                }
        return True
