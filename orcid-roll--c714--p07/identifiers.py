"""Validate an ORCID assertion without looking up the person."""
import re

IDENTIFIER = re.compile(
    r"(?:(?:https?://orcid\.org)/)?"
    r"([0-9]{4}-[0-9]{4}-[0-9]{4}-[0-9]{3}[0-9x]|[0-9]{15}[0-9x])",
    flags=re.IGNORECASE | re.ASCII,
)


def classify(value):
    """Return (status, canonical ID). CID syntax and MOD 11-2 are independent."""
    if value is None or isinstance(value, str) and not value.strip():
        return "missing", ""
    match = IDENTIFIER.fullmatch(value.strip()) if isinstance(value, str) else None
    if not match:
        return "bad_format", ""
    digits = match[1].replace("-", "").upper()
    total = 0
    for digit in digits[:-1]:
        total = (total + int(digit)) * 2
    remainder = (12 - total % 11) % 11
    expected = "X" if remainder == 10 else str(remainder)
    if digits[-1] != expected:
        return "bad_checksum", ""
    return "valid", "-".join(digits[i:i + 4] for i in range(0, 16, 4))
