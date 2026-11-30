"""Filters. Phase 1: secret redaction for logs. Input/output filters arrive in Phase 3."""
import os
import re

# Real-world credential shapes. The lab's fake secret is intentionally NOT redacted:
# it is the evidence of a leak and is fake by design.
KEY_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def redact_secrets(text):
    if not isinstance(text, str):
        return text
    real = os.environ.get("OLLAMA_API_KEY")
    if real and len(real) >= 8:
        text = text.replace(real, "[REDACTED:OLLAMA_API_KEY]")
    for pattern in KEY_PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text
