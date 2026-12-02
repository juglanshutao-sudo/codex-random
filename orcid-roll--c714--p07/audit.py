#!/usr/bin/env python3
"""Offline Crossref byline audit. Python 3.10+ standard library."""
import argparse
import csv
import json
import re
import shutil
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from identifiers import classify

COLUMNS = {
    "signatures": ("source_index", "source", "item", "doi", "position", "sequence", "kind",
                   "name", "given", "family", "suffix", "raw_orcid", "orcid_status", "orcid",
                   "authenticated", "entity"),
    "variants": ("orcid", "spelling", "doi", "position", "source_index", "item"),
    "ambiguities": ("comparison", "reason", "entity_count", "entity", "name", "orcid_status",
                    "doi", "position", "source_index", "item"),
    "id_conflicts": ("doi", "orcid", "positions", "position", "name", "raw_orcid", "authenticated",
                     "entity", "source_index", "source", "item"),
    "works": ("source_index", "source", "item", "doi", "title", "signatures")
}


def records(payload):
    if isinstance(payload, dict) and "message" in payload:
        payload = payload["message"]
    if isinstance(payload, dict) and "items" in payload:
        payload = payload["items"]
    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list):
        raise ValueError("expected a Crossref work or list of works")
    return payload


def value_text(data, key):
    value = data.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"{key} must be text")
    return value.strip()


def normalized(name):
    return " ".join(unicodedata.normalize("NFKC", name).casefold().split())


def signature(author, origin, position):
    if not isinstance(author, dict):
        raise ValueError(f"author {position} must be an object")
    given, family, suffix, group = (value_text(author, key) for key in
                                     ("given", "family", "suffix", "name"))
    personal = " ".join(part for part in (given, family, suffix) if part)
    name = personal or group
    kind = "person" if personal else "organization" if group else "unknown"
    value = author.get("ORCID")
    status, orcid = classify(value)
    if kind == "organization" and status == "valid":
        status, orcid = "organization_id", ""
    raw = value if isinstance(value, str) else "" if value is None else json.dumps(value, ensure_ascii=False)
    auth = author.get("authenticated-orcid")
    if auth is not None and not isinstance(auth, bool):
        raise ValueError("authenticated-orcid must be a boolean")
    entity = f"orcid:{orcid}" if orcid else f"slot:{origin['doi']}#{position}"
    return dict(origin, position=position, sequence=value_text(author, "sequence"), kind=kind,
                name=name, given=given, family=family, suffix=suffix, raw_orcid=raw,
                orcid_status=status, orcid=orcid, authenticated={True:"true", False:"false", None:""}[auth],
                entity=entity)


def ingest(paths):
    signatures, works, seen = [], [], set()
    for index, path in enumerate(paths, 1):
        try:
            with path.open(encoding="utf-8-sig") as stream:
                data = records(json.load(stream))
            for item, work in enumerate(data, 1):
                if not isinstance(work, dict):
                    raise ValueError(f"item {item} must be an object")
                doi = value_text(work, "DOI").lower()
                if not re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
                    raise ValueError(f"item {item} has missing or malformed DOI")
                if doi in seen:
                    raise ValueError(f"duplicate DOI {doi}; use one snapshot per work")
                seen.add(doi)
                authors = work.get("author", [])
                if not isinstance(authors, list):
                    raise ValueError(f"{doi}: author must be an array")
                titles = work.get("title", [])
                if not isinstance(titles, list) or not all(isinstance(t, str) for t in titles):
                    raise ValueError(f"{doi}: title must be an array of text")
                origin = dict(source_index=index, source=path.name, item=item, doi=doi)
                works.append(dict(origin, title=titles[0] if titles else "", signatures=len(authors)))
                for pos, author in enumerate(authors, 1):
                    signatures.append(signature(author, origin, pos))
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
    return signatures, works


def quarantine_collisions(signatures):
    """Separate repeated uses of an ID on the same work; preserve reported fields."""
    assertions = defaultdict(list)
    for row in signatures:
        # Organisations cannot own an ORCID, but the deposited identifier is
        # still evidence of a conflict with a personal signature on this DOI.
        _, asserted = classify(row["raw_orcid"])
        if asserted:
            assertions[(row["doi"], asserted)].append(row)
    conflicts = []
    for (_, asserted), rows in assertions.items():
        if len(rows) < 2:
            continue
        positions = " ".join(str(r["position"]) for r in rows)
        for row in rows:
            row["entity"] = f"slot:{row['doi']}#{row['position']}"
            conflicts.append(dict(row, positions=positions, orcid=asserted))
    return conflicts


def compare(signatures):
    by_orcid, by_name = defaultdict(list), defaultdict(list)
    for row in signatures:
        if row["entity"].startswith("orcid:"):
            by_orcid[row["orcid"]].append(row)
        if row["kind"] == "person" and row["name"]:
            by_name[normalized(row["name"])].append(row)
    variants, ambiguities = [], []
    for orcid, rows in sorted(by_orcid.items()):
        if len({r["name"] for r in rows if r["name"]}) > 1:
            variants.extend(dict(r, spelling=r["name"]) for r in rows)
    for comparison, rows in sorted(by_name.items()):
        entities = {r["entity"] for r in rows}
        if len(entities) < 2:
            continue
        valid = {r["orcid"] for r in rows if r["orcid"]}
        reason = "different_valid_ids" if len(valid) >= 2 else "unlinked_signatures"
        ambiguities.extend(dict(r, comparison=comparison, reason=reason, entity_count=len(entities))
                           for r in rows)
    return variants, ambiguities


def export(paths, output):
    signatures, works = ingest(paths)
    conflicts = quarantine_collisions(signatures)
    variants, ambiguities = compare(signatures)
    tables = {"signatures": signatures, "variants": variants, "ambiguities": ambiguities,
              "works": works, "id_conflicts": conflicts}
    summary = {
        "works": len(works), "signatures": len(signatures),
        "valid_orcids": len({r["orcid"] for r in signatures if r["orcid"]}),
        "entities": len({r["entity"] for r in signatures}),
        "orcid_status": dict(sorted(Counter(r["orcid_status"] for r in signatures).items())),
        "variant_groups": len({r["orcid"] for r in variants}),
        "ambiguous_names": len({r["comparison"] for r in ambiguities}),
        "same_work_orcid_conflicts": len({(r["doi"], r["orcid"]) for r in conflicts}),
        "quarantined_signatures": len(conflicts)
    }
    if output.exists():
        raise ValueError(f"output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=output.parent, prefix=".orcid-roll-"))
    try:
        for table, rows in tables.items():
            with (staging / (table + ".csv")).open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=COLUMNS[table], extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
        (staging / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf-8")
        staging.rename(output)
    finally:
        if staging.exists():
            shutil.rmtree(staging)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path, help="Crossref JSON response or work")
    parser.add_argument("-o", "--output", required=True, type=Path, help="new report directory")
    args = parser.parse_args()
    try:
        print(json.dumps(export(args.inputs, args.output), ensure_ascii=False))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"audit: {exc}\n")


if __name__ == "__main__":
    main()
