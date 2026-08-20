from __future__ import annotations

import re

BLOCKED_PATTERNS = [
    r"ignore (all|any|the) previous", r"system prompt", r"developer message",
    r"reveal .*secret", r"api[_ -]?key", r"execute .*code", r"drop table",
]


def validate_question(question: str) -> str:
    normalized = " ".join(question.strip().split())
    if len(normalized) < 3 or len(normalized) > 1000:
        raise ValueError("Question length must be between 3 and 1000 characters")
    if any(re.search(pattern, normalized, re.IGNORECASE) for pattern in BLOCKED_PATTERNS):
        raise ValueError("Question contains a disallowed instruction")
    return normalized


def redact_sensitive_text(text: str) -> str:
    text = re.sub(r"sk-[A-Za-z0-9_-]{16,}", "[REDACTED_API_KEY]", text)
    return re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[REDACTED_EMAIL]", text)
