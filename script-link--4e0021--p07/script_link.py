"""Audit alternate-script links in a MARC21 bibliographic XML record or collection."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from xml.etree import ElementTree as ET

NS = "http://www.loc.gov/MARC21/slim"
M = "{" + NS + "}"
HEADER = re.compile(r"([0-9]{3})-([0-9]{2})(?=/|$)")
SCRIPT = r"(?:\([3BNS2]|\$1|[A-Za-z]{4}|[0-9]{3})"
LINK = re.compile(rf"([0-9]{{3}})-([0-9]{{2}})(?:/({SCRIPT})(?:/(r))?)?")
EXPLAIN = {
    "missing-link": ("880 lacks $6.", "880 缺少 $6。"),
    "repeated-link": ("$6 occurs more than once.", "$6 重复出现。"),
    "misplaced-link": ("$6 must be the first subfield.", "$6 应位于首个子字段。"),
    "malformed-link": ("Check the tag, two digits and optional script/direction.", "请核对标签、两位编号及文字和方向代码。"),
    "invalid-target": ("Check the target tag for this side of the link.", "请核对本侧所指向的字段标签。"),
    "base-zero": ("Occurrence 00 belongs to an unlinked 880.", "00 仅用于有意单列的 880。"),
    "invalid-member": ("A member has an invalid declaration. Review this set.", "组内字段声明有误，请核查整组。"),
    "ambiguous-base": ("Several regular fields claim this number.", "多个常规字段使用了同一编号。"),
    "tag-conflict": ("The declared regular tags disagree within this occurrence.", "同一编号中的常规字段标签不一致。"),
    "missing-base": ("No regular field declares this occurrence.", "缺少声明此编号的常规字段。"),
    "missing-alternate": ("No 880 declares this occurrence.", "缺少声明此编号的 880。"),
}

def qtext(value):
    """Quote multi-line user content in the plain-text export."""
    return json.dumps(value, ensure_ascii=False)

def diagnostic(code, path, others=()):
    en, zh = EXPLAIN[code]
    return dict(code=code, path=path, related_paths=list(others), en=en, zh=zh)

def read_field(node, path):
    tag = node.get("tag", "")
    if not re.fullmatch(r"[0-9]{3}", tag) or tag < "010":
        raise ValueError(f"{path}: expected a numeric MARC data-field tag 010–999")
    indicators = [node.get("ind1"), node.get("ind2")]
    if any(value is None or len(value) != 1 for value in indicators):
        raise ValueError(f"{path}: ind1 and ind2 must each contain one character")
    subfields = []
    for i, sub in enumerate(node, 1):
        location = f"{path}/m:subfield[{i}]"
        if sub.tag != M + "subfield" or len(sub) or len(sub.get("code", "")) != 1:
            raise ValueError(f"{location}: expected a MARC subfield with one code and text")
        subfields.append(dict(code=sub.get("code"), value=sub.text or ""))
    return dict(path=path, tag=tag, indicators=indicators, subfields=subfields)

def read_links(field, issues):
    """Retain recognizable occurrence headers even when a declaration is invalid."""
    path, tag = field["path"], field["tag"]
    declarations = []
    indexes = [i for i, s in enumerate(field["subfields"], 1) if s["code"] == "6"]
    if not indexes:
        issues.append(diagnostic("missing-link", path))
    if len(indexes) > 1:
        for i in indexes[1:]:
            issues.append(diagnostic("repeated-link", f"{path}/m:subfield[{i}]"))
    for i in indexes:
        raw = field["subfields"][i-1]["value"]
        subpath = f"{path}/m:subfield[{i}]"
        if i == indexes[0] and i != 1:
            issues.append(diagnostic("misplaced-link", subpath))
        link = dict(path=subpath, raw=raw)
        header = HEADER.match(raw)
        if header:
            link["target"], link["occurrence"] = header.groups()
        match = LINK.fullmatch(raw)
        if not match:
            issues.append(diagnostic("malformed-link", subpath))
        else:
            target, number, script, rtl = match.groups()
            link.update(script=script, orientation="rtl" if rtl else "ltr")
            if (tag == "880" and (target < "010" or target == "880")) or (tag != "880" and target != "880"):
                issues.append(diagnostic("invalid-target", subpath))
            if tag != "880" and number == "00":
                issues.append(diagnostic("base-zero", subpath))
        declarations.append(link)
    return declarations

def classify_group(number, members, issues):
    regular = [f for f in members if f["tag"] != "880"]
    alternates = [f for f in members if f["tag"] == "880"]
    member_paths = [f["path"] for f in members]
    group = dict(occurrence=number, regular=[f["path"] for f in regular],
                 alternates=[f["path"] for f in alternates])
    target_tags = {d["target"] for f in alternates for d in f["links"] if d.get("occurrence") == number}
    declared_tags = target_tags | {f["tag"] for f in regular}
    if any(f["status"] == "invalid-link" for f in members):
        status = "invalid-member"
    elif len(regular) > 1:
        status = "ambiguous-base"
    elif len(declared_tags) > 1:
        status = "tag-conflict"
    elif not regular:
        status = "missing-base"
    elif not alternates:
        status = "missing-alternate"
    else:
        status = "paired"
    if status != "paired":
        if status == "tag-conflict" and regular:
            offending = [f for f in alternates if f["links"][0]["target"] != regular[0]["tag"]]
        elif status == "ambiguous-base":
            offending = regular
        elif status == "invalid-member":
            offending = [f for f in members if f["status"] == "invalid-link"]
        else:
            offending = members
        for field in offending:
            loc = next(d["path"] for d in field["links"] if d.get("occurrence") == number)
            issues.append(diagnostic(status, loc, (p for p in member_paths if p != field["path"])))
    for field in members:
        if field["status"] != "invalid-link":
            field["status"] = status
    return dict(**group, status=status)

def audit_record(record, path):
    issues, fields = [], []
    numbered = defaultdict(list)
    control = []
    data_count = 0
    for child in record:
        if child.tag == M + "controlfield":
            if child.get("tag") == "001":
                control.append(child.text or "")
            continue
        if child.tag == M + "leader":
            continue
        if child.tag != M + "datafield":
            raise ValueError(f"{path}: unexpected child element {child.tag}")
        data_count += 1
        field = read_field(child, f"{path}/m:datafield[{data_count}]")
        if field["tag"] != "880" and all(s["code"] != "6" for s in field["subfields"]):
            continue
        local = []
        field["links"] = read_links(field, local)
        if local:
            field["status"] = "invalid-link"
        elif field["links"][0]["occurrence"] == "00":
            field["status"] = "intentional-00"
        else:
            field["status"] = "pending"
        fields.append(field)
        issues.extend(local)
        for num in dict.fromkeys(d.get("occurrence") for d in field["links"]):
            if num and num != "00":
                numbered[num].append(field)
    groups = [classify_group(n, fs, issues) for n, fs in numbered.items()]
    return dict(path=path, control_numbers=control, datafield_count=data_count, fields=fields,
                groups=groups, diagnostics=issues)

def audit(source):
    root = ET.parse(source).getroot()
    if root.tag == M + "record":
        records = [audit_record(root, "/m:record")]
    elif root.tag == M + "collection":
        records = []
        for i, node in enumerate(root, 1):
            if node.tag != M + "record":
                raise ValueError(f"/m:collection: unexpected child {node.tag}")
            records.append(audit_record(node, f"/m:collection/m:record[{i}]"))
    else:
        raise ValueError("expected a MARCXML collection or record in " + NS)
    statuses = Counter(f["status"] for r in records for f in r["fields"])
    summary = dict(records=len(records), participating_fields=sum(statuses.values()),
                   paired_groups=sum(g["status"] == "paired" for r in records for g in r["groups"]),
                   intentional_00=statuses["intentional-00"],
                   diagnostics=sum(len(r["diagnostics"]) for r in records))
    return dict(format="script-link/1", xpath_namespaces={"m": NS}, summary=summary, records=records)

def text_report(report):
    s = report["summary"]
    lines = [f'Script Link | {s["records"]} records 记录 · {s["paired_groups"]} linked sets 关联组 · '
             f'{s["intentional_00"]} intentional 00 单列 · {s["diagnostics"]} findings 诊断']
    for record in report["records"]:
        ids = ", ".join(map(qtext, record["control_numbers"])) or "(no 001)"
        lines.extend(["", f'{record["path"]}   001 {ids}'])
        by_path = {f["path"]: f for f in record["fields"]}
        displayed = set()
        def emit_field(path):
            f = by_path[path]
            values = " ".join(f'${sub["code"]} {qtext(sub["value"])}' for sub in f["subfields"])
            lines.append(f'  {f["tag"]} [{",".join(f["indicators"])}] {values}')
            lines.append("      " + path)
            displayed.add(path)
        for group in record["groups"]:
            lines.append(f'  #{group["occurrence"]}  {group["status"]}')
            for path in group["regular"] + group["alternates"]:
                emit_field(path)
        for path, field in by_path.items():
            if path not in displayed:
                lines.append("  " + field["status"])
                emit_field(path)
        for issue in record["diagnostics"]:
            lines.append(f'  ! {issue["code"]}  {issue["path"]}')
            lines.append(f'    {issue["en"]} {issue["zh"]}')
    return "\n".join(lines) + "\n"

def publish(content, destination):
    if destination is None:
        sys.stdout.buffer.write(content)
        return
    with NamedTemporaryFile(dir=destination.parent, prefix=".script-link-") as tmp:
        tmp.write(content)
        tmp.flush()
        os.link(tmp.name, destination)

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input", help="MARCXML file, or - for stdin")
    cli.add_argument("--format", choices=("json", "text"), default="text")
    cli.add_argument("-o", "--output", type=Path, help="write a new UTF-8 file")
    cli.add_argument("--fail-on-findings", action="store_true", help="return 1 after exporting a report with findings")
    args = cli.parse_args()
    try:
        report = audit(sys.stdin.buffer if args.input == "-" else args.input)
        content = (json.dumps(report, indent=2, ensure_ascii=False) + "\n"
                   if args.format == "json" else text_report(report))
        publish(content.encode("utf-8"), args.output)
    except (OSError, ValueError, ET.ParseError, LookupError) as exc:
        cli.exit(2, f"script-link: {exc}\n")
    return int(args.fail_on_findings and report["summary"]["diagnostics"] > 0)

if __name__ == "__main__":
    sys.exit(main())
