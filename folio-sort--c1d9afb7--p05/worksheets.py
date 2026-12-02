"""Evidence-bound decisions for Folio Sort group reviews."""
import hashlib
import json
import re

SCHEMA = "folio-sort/worksheet-1"
DECISIONS = ("pending", "confirmed", "dismissed")
CONTROL_KINDS = ("control_conflict", "control_duplicate")
ISBN_KINDS = ("edition_hint", "isbn_title_conflict")


def packed(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def record_digest(element):
    """Include all MARC content, including fields outside the audit index."""
    digest = hashlib.sha256()
    for node in element.iter():
        text = node.text or ""
        if len(node) and not text.strip():
            text = ""
        tail = (node.tail or "") if node is not element else ""
        digest.update(packed([node.tag, sorted(node.attrib.items()), len(node), text,
                              tail if tail.strip() else ""]))
        digest.update(b"\n")
    return digest.hexdigest()


def case_key(kind, key):
    if kind in CONTROL_KINDS and isinstance(key, (list, tuple)) and len(key) == 2:
        if all(isinstance(value, str) and value for value in key):
            return ("control", *key)
    if kind in ISBN_KINDS and isinstance(key, str) and re.fullmatch(r"[0-9]{13}", key):
        return ("isbn", key)
    raise ValueError("expected a recognized kind and its matching control or ISBN key")


def read_decisions(path):
    try:
        with path.open(encoding="utf-8") as stream:
            data = json.load(stream)
        if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("cases"), list):
            raise ValueError("expected a Folio Sort worksheet with a cases list")
        items = {}
        for ordinal, row in enumerate(data["cases"], 1):
            if not isinstance(row, dict):
                raise ValueError(f"case {ordinal}: expected an object")
            try:
                key = case_key(row.get("kind"), row.get("key"))
            except ValueError as exc:
                raise ValueError(f"case {ordinal}: {exc}") from exc
            if key in items:
                raise ValueError(f"case {ordinal}: repeated case key")
            stamp = row.get("fingerprint")
            if not isinstance(stamp, str) or not re.fullmatch("[0-9a-f]{64}", stamp):
                raise ValueError(f"case {ordinal}: invalid evidence fingerprint")
            if row.get("decision") not in DECISIONS or not isinstance(row.get("note"), str):
                raise ValueError(f"case {ordinal}: expected pending/confirmed/dismissed and a text note")
            items[key] = {k: row[k] for k in ("kind", "key", "fingerprint", "decision", "note")}
        return items
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{path}: {exc}") from exc


def evidence_for(group, record):
    if group["kind"] in CONTROL_KINDS:
        return record["control"]["003"] + record["control"]["001"]
    return [s for s in record["isbns"] if s["isbn13"] == group["key"]]


def attach_reviews(report, prior):
    """Use the group key for continuity; bind decisions to exact group evidence."""
    paths = {s["id"]: s["path"] for s in report["sources"]}
    records = {r["ref"]: r for r in report["records"]}
    unmatched = dict(prior)
    for group in report["groups"]:
        key = case_key(group["kind"], group["key"])
        members = [records[ref] for ref in group["records"]]
        signatures = sorted((paths[r["source"]], r["record_sha256"]) for r in members)
        stamp = hashlib.sha256(packed([SCHEMA, key, group["kind"], signatures])).hexdigest()
        previous = unmatched.pop(key, None)
        group["fingerprint"] = stamp
        if previous is None:
            review = {"status": "pending", "note": ""}
        elif stamp == previous["fingerprint"]:
            review = {"status": previous["decision"], "note": previous["note"]}
        else:
            review = {"status": "changed", "note": "", "prior_decision": previous["decision"],
                      "prior_note": previous["note"], "prior_fingerprint": previous["fingerprint"]}
        group["review"] = review
    report["retired_cases"] = list(unmatched.values())


def worksheet(report):
    records = {r["ref"]: r for r in report["records"]}
    paths = {s["id"]: s["path"] for s in report["sources"]}
    cases = []
    for group in report["groups"]:
        review = group["review"]
        members = []
        for ref in group["records"]:
            r = records[ref]
            members.append({"ref": ref, "source": paths[r["source"]], "title": r["title"],
                            "edition": r["edition"], "identity": r["identity"],
                            "evidence": evidence_for(group, r)})
        row = {k: group[k] for k in ("kind", "key", "fingerprint")}
        row.update(members=members, decision=review["status"], note=review["note"])
        if review["status"] == "changed":
            row.update(decision="pending", previous=review)
        cases.append(row)
    return {"schema": SCHEMA, "cases": cases, "retired_cases": report["retired_cases"]}
