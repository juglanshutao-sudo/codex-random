"""Map inventory changes to SARIF 2.1 locations for CI annotations."""

from hashlib import sha256
from pathlib import Path, PurePosixPath
from urllib.parse import quote


RULES = {
    "removed": "Published reference target disappeared",
    "absent": "Watched reference target absent in both inventories",
    "moved": "Published reference target changed URI",
}


def location(path, line=None):
    path = Path(path)
    uri = path.as_uri() if path.is_absolute() else quote(path.as_posix(), safe="/")
    physical = {"artifactLocation": {"uri": uri}}
    if line is not None:
        physical["region"] = {"startLine": line}
    return {"physicalLocation": physical}


def consumer_location(label):
    if not label:
        return None
    path, sep, number = label.rpartition(":")
    if not sep or not number.isascii() or not number.isdecimal() or len(number) > 9:
        return None
    normalized = PurePosixPath(path)
    if (not path or normalized.is_absolute() or ".." in normalized.parts or
            ":" in path or "\\" in path or int(number) < 1):
        return None
    return location(normalized, int(number))


def sarif_report(report, new_path, watch_path):
    results = []
    for row in report["results"]:
        status = row["status"]
        if status not in RULES:
            continue
        key = (status, row["type"], row["name"])
        change = RULES[status]
        message = f"{change}. {row['type']} {row['name']}"
        if status == "moved":
            message += f" ({row['before']!r} → {row['after']!r})"
        if row["same_uri_additions"]:
            message += ". Same-URI candidate(s): " + ", ".join(row["same_uri_additions"])
        locations = [location(watch_path, watch["line"]) for watch in row["watches"]]
        finding = {
            "ruleId": f"inventory/{status}",
            "level": "error" if row["blocking"] else "warning",
            "message": {"text": message},
            "locations": locations or [location(new_path)],
            "partialFingerprints": {"inventoryKey/v1": sha256("\0".join(key).encode()).hexdigest()},
            "properties": {"blocking": row["blocking"], "before": row["before"],
                           "after": row["after"]},
        }
        related = []
        for watch in row["watches"]:
            target = consumer_location(watch["consumer"])
            if target is not None:
                target.update(id=len(related) + 1, message={"text": watch["consumer"]})
                related.append(target)
        if related:
            finding["relatedLocations"] = related
        results.append(finding)
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json", "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "Inv Delta", "rules": [
                {"id": f"inventory/{state}", "shortDescription": {"text": title}}
                for state, title in RULES.items()
            ]}},
            "results": results, "properties": {key: value for key, value in report.items()
                                              if key != "results"},
        }],
    }
