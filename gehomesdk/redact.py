"""Redaction helpers for SmartHQ identifiers, URLs, and logs."""

import logging
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REDACTED = "**REDACTED**"
_URL_PATTERN = re.compile(r"(https?|wss?)://[^\s'\"<>]+", re.IGNORECASE)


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
