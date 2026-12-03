"""Audit explicit Crossref update notices in saved REST JSON, entirely offline."""
import argparse
from collections import defaultdict
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import string
import sys
import tempfile
from urllib.parse import unquote, urlsplit

SCHEMA = "notice-trails/1"
SCOPE = "Only explicit links in these snapshots were checked. An absent link gives no clearance."
ASCII_LOWER = str.maketrans(string.ascii_uppercase, string.ascii_lowercase)


def doi_key(value):
    if not isinstance(value, str):
        raise ValueError("expected a DOI string")
    name = value.strip()
    if not name.isprintable():
        raise ValueError("invalid control character in DOI")
    if name.lower().startswith(("https://", "http://")):
        url = urlsplit(name)
        if url.netloc.lower() not in {"doi.org", "dx.doi.org"} or url.query or url.fragment:
            raise ValueError("use a doi.org URL with an encoded DOI path and no query or fragment")
        if re.search(r"%(?![0-9a-fA-F]{2})", url.path):
            raise ValueError("invalid percent escape in DOI URL")
        name = unquote(url.path[1:], errors="strict")
    elif name[:4].lower() == "doi:":
        name = name[4:].strip()
    if not re.fullmatch(r"10\.[0-9]+(?:\.[0-9]+)*/[^\s]+", name) or not name.isprintable():
        raise ValueError("expected a DOI beginning with 10. and containing a suffix")
    return name.translate(ASCII_LOWER)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read_json(data, origin):
    try:
        return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_keys)
    except (ValueError, RecursionError) as error:
        raise ValueError(f"{origin}: invalid JSON: {error}") from error


def as_text(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def bibliography(data, name):
    entries = {}
    for number, line in enumerate(data.decode("utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            doi = doi_key(line)
        except ValueError as error:
            raise ValueError(f"{name}:{number}: {error}") from error
        entries.setdefault(doi, []).append(number)
    if not entries:
        raise ValueError(f"{name}: bibliography contains no DOI lines")
    return entries


def work_items(payload):
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("expected a Crossref success envelope")
    message = payload.get("message")
    kind = payload.get("message-type")
    if kind == "work" and isinstance(message, dict):
        yield "/message", message
    elif kind == "work-list" and isinstance(message, dict) and isinstance(message.get("items"), list):
        for index, item in enumerate(message["items"]):
            yield f"/message/items/{index}", item
    else:
        raise ValueError("expected a Crossref work or work-list response")


def date_evidence(updated):
    """Read each Crossref encoding independently; keep an audit trail on disagreement."""
    if not isinstance(updated, dict):
        return {}, []
    valid, invalid = {}, []
    for key in ("date-parts", "date-time", "timestamp"):
        if key not in updated:
            continue
        value = updated[key]
        try:
            if key == "date-parts":
                if not (isinstance(value, list) and len(value) == 1 and isinstance(value[0], list)
                        and 1 <= len(value[0]) <= 3 and all(type(n) is int for n in value[0])):
                    raise ValueError()
                parts = value[0]
                datetime.date(*(parts + [1] * (3-len(parts))))
                valid[key] = "-".join(f"{n:04d}" if i == 0 else f"{n:02d}" for i,n in enumerate(parts))
            elif key == "date-time":
                if not isinstance(value, str):
                    raise ValueError()
                valid[key] = datetime.datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
            else:
                if type(value) is not int:
                    raise ValueError()
                instant = datetime.datetime(1970, 1, 1) + datetime.timedelta(milliseconds=value)
                valid[key] = instant.date().isoformat()
        except (ValueError, OverflowError, TypeError):
            invalid.append(key)
    return valid, invalid


class Index:
    def __init__(self):
        self.records = defaultdict(list)
        self.pairs = defaultdict(list)
        self.diagnostics = []
        self.sources = []

    def read(self, path, data):
        sid = "S" + str(len(self.sources) + 1)
        payload = read_json(data, path)
        count = 0
        try:
            for pointer, work in work_items(payload):
                if not isinstance(work, dict):
                    raise ValueError(f"{pointer} must be a work object")
                try:
                    doi = doi_key(work.get("DOI"))
                except ValueError as error:
                    raise ValueError(f"{pointer}/DOI: {error}") from error
                self.records[doi].append({"source": sid, "pointer": pointer})
                for field in ("update-to", "updated-by"):
                    if field in work:
                        self.read_links(work[field], doi, field, sid, f"{pointer}/{field}")
                count += 1
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        self.sources.append({"id": sid, "name": path.name, "sha256": digest(data), "works": count})

    def read_links(self, links, doi, field, sid, pointer):
        def issue(location, message):
            self.diagnostics.append({"record_doi": doi, "source": sid, "pointer": location, "issue": message})
        if not isinstance(links, list):
            issue(pointer, "expected an array of update assertions")
            return
        for position, item in enumerate(links):
            location = f"{pointer}/{position}"
            if not isinstance(item, dict):
                issue(location, "expected an update assertion object")
                continue
            try:
                other = doi_key(item.get("DOI"))
            except ValueError as error:
                issue(location, f"unresolved linked DOI: {error}")
                continue
            pair = (doi, other) if field == "update-to" else (other, doi)
            representations, invalid = date_evidence(item.get("updated"))
            values = list(representations.values())
            # A year or month can agree with a more precise date.
            disagree = any(not (a.startswith(b) or b.startswith(a)) for a in values for b in values)
            witness = {
                "source": sid, "pointer": location, "record_doi": doi, "field": field,
                "type": as_text(item.get("type")), "reported_by": as_text(item.get("source")),
                "date": next(iter(values), None), "record_id": item.get("record-id"),
            }
            if disagree or invalid:
                witness["date_fields"] = representations
                witness["invalid_date_fields"] = invalid
                witness["date_conflict"] = disagree
                for key in invalid:
                    issue(location + "/updated/" + key, "invalid date representation")
            self.pairs[pair].append(witness)

    def dossier(self, entries, manifest):
        edges = []
        incoming = defaultdict(list)
        outgoing = defaultdict(list)
        for (notice, affected), witnesses in sorted(self.pairs.items()):
            if notice not in entries and affected not in entries:
                continue
            types = sorted({w["type"] for w in witnesses if w["type"]})
            dates = sorted({d for w in witnesses for d in (w.get("date_fields") or {"primary":w["date"]}).values() if d})
            flags = []
            if any(w.get("date_conflict") for w in witnesses):
                flags.append("conflicting date representations within witness")
            if any(w.get("invalid_date_fields") for w in witnesses):
                flags.append("invalid date representation in witness")
            if len(types) > 1:
                flags.append("multiple reported types")
            if len(dates) > 1:
                flags.append("multiple reported dates")
            if notice == affected:
                flags.append("same DOI on both ends")
            elif (affected, notice) in self.pairs:
                flags.append("links reported in both directions")
            if notice not in self.records:
                flags.append("notice record absent")
            if affected not in self.records:
                flags.append("affected work record absent")
            for key in ("type", "date", "reported_by"):
                if any(w[key] is None for w in witnesses):
                    flags.append(f"missing or unreadable {key} in witness")
            edge_id = f"L{len(edges) + 1}"
            edges.append({"id": edge_id, "notice": notice, "affected_work": affected,
                          "types": types, "dates": dates, "review": flags, "witnesses": witnesses})
            incoming[affected].append(edge_id)
            outgoing[notice].append(edge_id)

        incomplete = {item["record_doi"] for item in self.diagnostics}
        citations = []
        for doi, lines in entries.items():
            records = self.records.get(doi, [])
            linked = bool(incoming[doi] or outgoing[doi])
            if linked:
                coverage = "linked with record" if records else "linked without local record"
            else:
                coverage = "record without resolved links" if records else "absent from snapshots"
            citations.append({"doi": doi, "bibliography_lines": lines, "coverage": coverage,
                              "records": records, "has_unresolved_assertions": doi in incomplete,
                              "as_affected_work": incoming[doi], "as_notice": outgoing[doi]})
        return {"schema": SCHEMA, "scope": SCOPE, "bibliography": manifest, "snapshots": self.sources,
                "citations": citations, "links": edges, "snapshot_issues": self.diagnostics}


def build(bib, files):
    bib_data = bib.read_bytes()
    entries = bibliography(bib_data, bib.name)
    index = Index()
    # Portable source IDs depend on input names and bytes, independent of shell glob order.
    sources = [(p, p.read_bytes()) for p in files]
    if len({p.resolve() for p in files}) != len(files):
        raise ValueError("the same snapshot path was supplied more than once")
    for path, data in sorted(sources, key=lambda s: (s[0].name, digest(s[1]))):
        index.read(path, data)
    return index.dossier(entries, {"name": bib.name, "sha256": digest(bib_data)})


def render(report):
    yield "NOTICE TRAILS  |  Bibliography review"
    yield report["scope"]
    yield ""
    for entry in report["citations"]:
        yield f"{entry['doi']}    [{entry['coverage']}]"
        yield "  bibliography lines  " + ", ".join(map(str, entry["bibliography_lines"]))
        for role, ids in (("affected work", entry["as_affected_work"]), ("notice", entry["as_notice"])):
            if ids:
                yield f"  {role:<18}" + ", ".join(ids)
        if entry["has_unresolved_assertions"]:
            yield "  unresolved assertions in the local record; inspect snapshot issues"
    yield ""
    yield "DIRECT LINKS   notice -> affected work"
    for edge in report["links"]:
        yield f"{edge['id']}  {edge['notice']} -> {edge['affected_work']}"
        if edge["review"]:
            yield "  Review: " + " / ".join(edge["review"])
        for w in edge["witnesses"]:
            info = [w["type"] or "type?", w["date"] or "date?", w["reported_by"] or "source?"]
            if w["record_id"] is not None:
                info.append("record " + str(w["record_id"]))
            yield "  " + " | ".join(info) + f"  {w['source']}#{w['pointer']}"
            for field, value in w.get("date_fields", {}).items():
                yield f"    {field}: {value}"
    for issue in report["snapshot_issues"]:
        yield f"  Issue on {issue['record_doi']}: {issue['source']}#{issue['pointer']}  {issue['issue']}"
    yield ""
    yield "INPUTS   SHA-256"
    for src in [report["bibliography"], *report["snapshots"]]:
        yield f"  {src.get('id', 'B')}  {src['name']}  {src['sha256']}"


def publish(path, content):
    if path is None:
        sys.stdout.write(content)
        return
    # Publish only a completed file. The hard link also guards against concurrent overwrite.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as staging:
        tmp = Path(staging.name)
    try:
        tmp.write_text(content, encoding="utf-8")
        os.link(tmp, path)
    finally:
        tmp.unlink()


def trace(report, edge_id, files):
    edge = next((row for row in report["links"] if row["id"] == edge_id), None)
    if edge is None:
        raise ValueError("unknown link ID in this bibliography: " + edge_id)
    sources = {row["id"]:row for row in report["snapshots"]}
    expected = {(sources[w["source"]]["name"], sources[w["source"]]["sha256"])
                for w in edge["witnesses"]}
    documents = {}
    for path in files:
        raw = path.read_bytes()
        key = (path.name, digest(raw))
        if key in expected:
            documents[key] = read_json(raw, path)
    witnesses = []
    for witness in edge["witnesses"]:
        src = sources[witness["source"]]
        key = (src["name"], src["sha256"])
        if key not in documents:
            raise ValueError("snapshot changed since audit: " + src["name"])
        value = documents[key]
        for part in witness["pointer"].split("/")[1:]:
            key_part = part.replace("~1", "/").replace("~0", "~")
            value = value[int(key_part)] if isinstance(value, list) else value[key_part]
        witnesses.append({"snapshot":src["name"], "sha256":src["sha256"],
                          "pointer":witness["pointer"], "assertion":value})
    return {"link":edge_id, "notice":edge["notice"], "affected_work":edge["affected_work"],
            "review":edge["review"], "source_assertions":witnesses}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit", help="inspect a DOI list against one or more snapshots")
    audit.add_argument("--format", choices=("text", "json"), default="text")
    audit.add_argument("-o", "--output", type=Path, help="create a new report file (default stdout)")
    verify = commands.add_parser("verify", help="rebuild a JSON dossier and compare all fields")
    verify.add_argument("dossier", type=Path)
    inspect = commands.add_parser("trace", help="extract the original JSON assertions behind one report link")
    inspect.add_argument("link_id", help="ID from the same audit, for example L1")
    for command in (audit, verify, inspect):
        command.add_argument("bibliography", type=Path, help="UTF-8, one DOI per line")
        command.add_argument("snapshot", type=Path, nargs="+", help="Crossref REST work or work-list JSON")
    args = parser.parse_args(argv)
    try:
        report = build(args.bibliography, args.snapshot)
        if args.command == "trace":
            print(json.dumps(trace(report, args.link_id, args.snapshot), ensure_ascii=False, indent=2))
        elif args.command == "verify":
            saved = read_json(args.dossier.read_bytes(), args.dossier)
            if json.dumps(report, sort_keys=True) != json.dumps(saved, sort_keys=True):
                print("Mismatch: dossier differs from a rebuild using the supplied inputs.", file=sys.stderr)
                return 1
            print(f"Verified {len(report['citations'])} DOI entries and {len(report['links'])} direct links.")
        else:
            result = (json.dumps(report, ensure_ascii=False, indent=2)
                      if args.format == "json" else "\n".join(render(report)))
            publish(args.output, result + "\n")
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(2, f"notice-trails: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
