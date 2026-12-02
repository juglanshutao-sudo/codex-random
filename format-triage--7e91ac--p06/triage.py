"""Summarize object-level JHOVE XML reports. Python 3.10+."""
import argparse
import csv
import hashlib
import json
import os
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.parsers import expat


NS = {"http://hul.harvard.edu/ois/xml/ns/jhove",
      "http://schema.openpreservation.org/ois/xml/ns/jhove"}
FIELDS = {"reportingModule": "module", "status": "status", "size": "size",
          "format": "format", "mimeType": "mime"}
OBJECT_COLS = ["report", "ordinal", "uri", "module", "module_release", "format",
               "mime", "size", "status", "action", "messages", "review_reasons"]
MSG_COLS = ["report", "ordinal", "uri", "message_no", "signature", "severity",
            "id", "text", "detail", "offset", "info_link"]
BASE = ("jhove", "repInfo")


def sign(module, severity, code, message):
    basis = [module, severity, "id", code] if code else [module, severity, "text", message]
    return hashlib.sha256(json.dumps(basis, ensure_ascii=False).encode("utf8")).hexdigest()


class Collector:
    def __init__(self, objects, messages):
        self.objects = objects
        self.messages = messages
        self.groups = {}
        self.actions = Counter()
        self.total_messages = 0
        self.reason_counts = Counter()

    def record(self, obj, messages):
        seen = set()
        for i, msg in enumerate(messages, start=1):
            key = sign(obj["module"], msg["severity"], msg["id"], msg["text"])
            if key not in self.groups:
                self.groups[key] = dict(signature=key, module=obj["module"],
                                        severity=msg["severity"], id=msg["id"],
                                        example_text=msg["text"], occurrences=0, objects=0)
            group = self.groups[key]
            group["occurrences"] += 1
            group["objects"] += key not in seen
            seen.add(key)
            self.messages.writerow({**{k: obj[k] for k in ("report", "ordinal", "uri")},
                                    **msg, "message_no": i, "signature": key})
        reasons = []
        status = obj["status"].strip().casefold()
        module = obj["module"].strip().casefold()
        if status != "well-formed and valid":
            reasons.append("status_requires_review" if status else "missing_status")
        if not module:
            reasons.append("missing_module")
        elif module == "bytestream":
            reasons.append("generic_module")
        for severity in sorted({m["severity"] for m in messages} - {"info"}):
            reasons.append("message_" + (severity if severity in {"error", "warning"} else "other"))
        reasons = list(dict.fromkeys(reasons))
        self.reason_counts.update(reasons)
        obj["action"] = "review" if reasons else "pass"
        obj["review_reasons"] = "|".join(reasons)
        self.actions[obj["action"]] += 1
        self.total_messages += len(messages)
        self.objects.writerow({**obj, "messages": len(messages)})


def parse_report(path, collector):
    """Discard metadata subtrees and retain messages only until their object ends."""
    parser = expat.ParserCreate(namespace_separator=" ")
    stack = []
    namespace = None
    obj = {}
    messages = []
    capture = None
    attrs = {}
    chunks = []
    ordinal = 0

    def start(tag, attrib):
        nonlocal namespace, obj, capture, attrs, ordinal
        uri, _, name = tag.rpartition(" ")
        if not stack:
            if name != "jhove" or uri not in NS:
                raise ValueError("expected JHOVE XML report namespace")
            namespace = uri
        stack.append(name if uri == namespace else None)
        at = tuple(stack)
        if at == BASE:
            ordinal += 1
            obj = dict.fromkeys(OBJECT_COLS, "")
            obj.update(report=str(path), ordinal=ordinal, uri=attrib.get("uri", ""))
        if at[:-1] == BASE and name in FIELDS and uri == namespace:
            capture = name
            attrs = attrib
            chunks.clear()
        elif at == (*BASE, "messages", "message"):
            capture = "message"
            attrs = attrib
            chunks.clear()

    def end(tag):
        nonlocal capture
        at = tuple(stack)
        if capture and at[-1] == capture and len(stack) in (3, 4):
            value = "".join(chunks)
            if capture == "message":
                messages.append({"severity": attrs.get("severity", "unknown").lower(),
                                 "id": attrs.get("id", ""), "text": value,
                                 "detail": attrs.get("subMessage", ""),
                                 "offset": attrs.get("offset", ""),
                                 "info_link": attrs.get("infoLink", "")})
            else:
                obj[FIELDS[capture]] = value.strip()
                if capture == "reportingModule":
                    obj["module_release"] = attrs.get("release", "")
            capture = None
            chunks.clear()
        if at == BASE:
            collector.record(obj, messages)
            messages.clear()
        stack.pop()

    def reject_doctype(*unused):
        raise ValueError("DOCTYPE is unsupported")

    parser.StartDoctypeDeclHandler = reject_doctype
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = lambda data: chunks.append(data) if capture else None
    try:
        with path.open("rb") as stream:
            parser.ParseFile(stream)
        if not ordinal:
            raise ValueError("no object-level repInfo records")
    except (expat.ExpatError, ValueError) as exc:
        raise ValueError(f"{path}, line {parser.CurrentLineNumber}: {exc}") from exc


def writer(stack, dest, columns):
    stream = stack.enter_context(dest.open("w", encoding="utf-8", newline=""))
    result = csv.DictWriter(stream, fieldnames=columns)
    result.writeheader()
    return result


def run(reports, dest):
    if os.path.lexists(dest):
        raise ValueError(f"output already exists: {dest}")
    if len({path.resolve() for path in reports}) != len(reports):
        raise ValueError("duplicate input report")
    with TemporaryDirectory(dir=dest.parent) as temp:
        stage = Path(temp) / "result"
        stage.mkdir()
        with ExitStack() as stack:
            coll = Collector(writer(stack, stage / "objects.csv", OBJECT_COLS),
                             writer(stack, stage / "messages.csv", MSG_COLS))
            for path in reports:
                parse_report(path, coll)
        # Stream the queue from the completed object table. Large collections
        # do not require keeping every object or filename in memory.
        with (stage / "objects.csv").open(encoding="utf-8", newline="") as source:
            with ExitStack() as stack:
                queue = writer(stack, stage / "review-queue.csv",
                               ["report", "ordinal", "uri", "module", "status", "review_reasons"])
                for obj in csv.DictReader(source):
                    if obj["action"] == "review":
                        queue.writerow({key: obj[key] for key in queue.fieldnames})
        groups = sorted(coll.groups.values(), key=lambda g: (-g["objects"],
                                                              -g["occurrences"], g["signature"]))
        summary = {"schema_version": 2, "reports": [str(p) for p in reports],
                   "objects": sum(coll.actions.values()), "review": coll.actions["review"],
                   "pass": coll.actions["pass"], "messages": coll.total_messages, "groups": groups,
                   "review_reason_counts": dict(sorted(coll.reason_counts.items()))}
        (stage / "summary.json").write_text(json.dumps(summary, ensure_ascii=False,
                                                        indent=2) + "\n", encoding="utf-8")
        stage.rename(dest)
    return summary


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", type=Path, nargs="+", help="JHOVE XML output from the XML handler")
    p.add_argument("-o", "--output", required=True, type=Path, help="new output directory")
    p.add_argument("--fail-on-review", action="store_true", help="exit 1 if the review queue is nonempty")
    args = p.parse_args(argv)
    try:
        summary = run(args.reports, args.output)
    except (ValueError, OSError) as exc:
        print(f"format-triage: {exc}", file=sys.stderr)
        return 2
    print(f"{summary['objects']} objects, {summary['review']} for review, "
          f"{summary['messages']} messages in {len(summary['groups'])} groups → {args.output}")
    return int(args.fail_on_review and summary["review"] > 0)


if __name__ == "__main__":
    sys.exit(main())
