"""Content fingerprints for a two-file Trigger Folio package."""
import hashlib
import json


def digest(data):
    return hashlib.sha256(data).hexdigest()


def seal(report):
    """Fingerprint the JSON values, excluding the fingerprint field itself."""
    fields = {k: v for k, v in report.items() if k != "metadata_sha256"}
    blob = json.dumps(fields, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return digest(blob.encode("utf-8"))
