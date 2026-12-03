"""OGC delivery completeness and bounded USGS source-query evidence."""
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit


@dataclass(frozen=True)
class Scope:
    url: str
    evidence: str
    filters: tuple
    start: object
    stop: object   # exclusive, microsecond-precision successor of the OGC endpoint

    def record(self):
        return dict(url=self.url, evidence=self.evidence, start=self.start.isoformat(),
                    end_exclusive=self.stop.isoformat(), filters=dict(self.filters))


def page_links(doc):
    links = doc.get("links", [])
    if not isinstance(links, list):
        raise ValueError("OGC links must be an array")
    for link in links:
        if not isinstance(link, dict) or not isinstance(link.get("href"), str) or not link["href"].strip():
            raise ValueError("OGC link must have a nonempty href")
        rel = link.get("rel", "")
        if not isinstance(rel, str) or ("rel" in link and not rel.strip()):
            raise ValueError("invalid OGC link relation")
        pagination = {v.lower() for v in rel.split()} & {"previous", "prev", "next"}
        params = parse_qs(urlsplit(link["href"]).query, keep_blank_values=True)
        if pagination or (rel.lower() == "self" and ({"cursor", "offset", "startindex"} & {k.lower() for k in params})):
            raise ValueError("incomplete paginated snapshot; supply the full export (pagination link/cursor)")
    count = len(doc["features"])
    for key in ("numberReturned", "numberMatched"):
        if key in doc:
            n = doc[key]
            if type(n) is not int or n < 0:
                raise ValueError(f"invalid OGC {key}: expected a nonnegative integer")
            if n != count:
                raise ValueError(f"incomplete or inconsistent snapshot: {key}={n}, file has {count} features")
    return links


def usgs_scope(url, provenance, instant):
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.netloc.lower() != "api.waterdata.usgs.gov":
        return None
    if not re.fullmatch(r"/ogcapi/v\d+/collections/continuous/items/?", parts.path):
        return None
    q = parse_qs(parts.query, keep_blank_values=True)
    if any(k.lower() in {"cursor", "offset", "startindex"} for k in q):
        raise ValueError("incomplete paginated query in source evidence")
    window = q.pop("time", None)
    if window is None:
        return None
    if len(window) != 1:
        raise ValueError("ambiguous source time filter")
    times = window[0].split("/")
    if len(times) > 2 or ".." in times:
        return None
    start, end = instant(times[0]), instant(times[-1])
    if start > end:
        raise ValueError("reversed source time filter")
    for transport_key in ("f", "limit"):
        q.pop(transport_key, None)
    query = tuple(sorted((key, tuple(sorted(values))) for key, values in q.items()))
    return Scope(url, provenance, query, start, end + timedelta(microseconds=1))


def resolve_scope(doc, digest, manifest, instant):
    urls = [(link["href"], "GeoJSON self link") for link in doc.get("links", []) if link.get("rel") == "self"]
    if doc.get("synthetic") is True and isinstance(doc.get("synthetic_parent_query"), str):
        urls.append((doc["synthetic_parent_query"], "declared synthetic test window"))
    if manifest:
        entries = json.loads(Path(manifest).read_bytes())
        if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
            raise ValueError("source manifest must contain an array of source entries")
        for entry in entries:
            if entry.get("sha256") == digest:
                if not isinstance(entry.get("source"), str):
                    raise ValueError("manifest match lacks a source URL")
                urls.append((entry["source"], "SHA-256 source manifest"))
    scopes = [s for url, evidence in urls if (s := usgs_scope(url, evidence, instant)) is not None]
    if scopes and any((s.start, s.stop, s.filters) != (scopes[0].start, scopes[0].stop, scopes[0].filters) for s in scopes):
        raise ValueError("conflicting source query evidence")
    return scopes[0] if scopes else None
