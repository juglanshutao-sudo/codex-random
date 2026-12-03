"""Check the syntax of optional offline origin and visit declarations."""
import re
from urllib.parse import urlsplit


# RFC 3986 uses ASCII here. Non-ASCII origin components can be percent encoded.
ATOM = r"(?:[A-Za-z0-9._~!$&'()*+,;=-]|%[0-9A-Fa-f]{2})"
PATH = re.compile(rf"(?:{ATOM}|[:@/])*")
QUERY = re.compile(rf"(?:{ATOM}|[:@/?])*")
AUTHORITY = re.compile(rf"(?:(?:{ATOM}|:)*@)?(?:\[[^\]]+\]|{ATOM}*)(?::[0-9]*)?")


def absolute_origin(value):
    if not re.match(r"^[A-Za-z][A-Za-z0-9+.\-]*:", value):
        return False
    # urlsplit normally strips ASCII controls. Reject them before it can.
    if any(ord(c) <= 32 or ord(c) >= 127 for c in value):
        return False
    try:
        uri = urlsplit(value)
        if not AUTHORITY.fullmatch(uri.netloc):
            return False
        if uri.scheme in {"http", "https", "ftp", "git", "ssh"} and not uri.hostname:
            return False
    except ValueError:
        return False
    return bool(PATH.fullmatch(uri.path) and QUERY.fullmatch(uri.query) and QUERY.fullmatch(uri.fragment))


def declarations(qualifiers, core_pattern):
    result = {}
    if "origin" in qualifiers:
        origin = qualifiers["origin"]
        result["origin"] = {
            "value": origin, "status": "unverified_declaration" if absolute_origin(origin) else "invalid_uri",
        }
    if "visit" in qualifiers:
        visit = qualifiers["visit"]
        match = core_pattern.fullmatch(visit)
        if not match or match[1] != "snp":
            status = "invalid_snapshot_id"
        elif "origin" not in result:
            status = "ignored_without_origin"
        elif result["origin"]["status"] == "invalid_uri":
            status = "invalid_origin_context"
        else:
            status = "unverified_declaration"
        result["visit"] = {"value": visit, "status": status}
    return result
