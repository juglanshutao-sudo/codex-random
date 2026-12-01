#!/usr/bin/env python3
"""Reconstruct witness texts from an inline TEI P5 apparatus."""
import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from lxml import etree as ET

VERSION = "1.0"
TEI = "{http://www.tei-c.org/ns/1.0}"
ID = "{http://www.w3.org/XML/1998/namespace}id"
BLOCK = {"p", "l", "head", "ab", "item", "sp", "speaker", "stage", "cell"}
SKIP = {"note", "witDetail", "listWit", "facsimile", "figure", "fw", "del", "teiHeader"}
BREAK = "\x00"  # Not legal in XML character data.


def name(node):
    if isinstance(node.tag, str) and node.tag.startswith(TEI):
        return node.tag[len(TEI):]
    return ""


def plain(raw):
    """Collapse XML layout whitespace and preserve only TEI structural line breaks."""
    lines = [re.sub(r"[ \t\r\n]+", " ", part).strip(" \t\r\n") for part in raw.split(BREAK)]
    return "\n".join(line for line in lines if line)


def choices(app):
    for node in app:
        if name(node) in {"lem", "rdg"}:
            yield node
        elif name(node) == "rdgGrp":
            yield from choices(node)


class InputError(ValueError):
    pass


class Edition:
    def __init__(self, filename):
        raw = Path(filename).read_bytes()
        parser = ET.XMLParser(resolve_entities=False, no_network=True, load_dtd=False,
                              remove_comments=True, remove_pis=True)
        self.root = ET.fromstring(raw, parser)
        self.tree = self.root.getroottree()
        if self.tree.docinfo.doctype:
            raise InputError("DTD declarations are unsupported. Supply standalone TEI XML.")
        if name(self.root) != "TEI":
            raise InputError("Expected a TEI root in the P5 namespace.")
        self.text = self.root.find(TEI + "text")
        if self.text is None:
            raise InputError("Missing TEI text.")
        declarations = self.root.findall(f"{TEI}teiHeader/{TEI}encodingDesc/{TEI}variantEncoding")
        if len(declarations) != 1 or (declarations[0].get("method"), declarations[0].get("location")) != ("parallel-segmentation", "internal"):
            raise InputError("Declare internal parallel-segmentation in teiHeader/encodingDesc/variantEncoding.")
        self.source = {"file": Path(filename).name, "sha256": hashlib.sha256(raw).hexdigest(),
                       "title": plain(self.root.xpath("string(t:teiHeader/t:fileDesc/t:titleStmt/t:title[1])", namespaces={"t": TEI[1:-1]}))}
        self.witnesses = {}
        self.groups = {}
        for node in self.root.iter(TEI + "listWit", TEI + "witness"):
            ident = node.get(ID)
            if name(node) == "listWit":
                if ident:
                    self.groups[ident] = {w.get(ID) for w in node.iter(TEI+"witness") if w.get(ID)}
            else:
                if not ident:
                    raise InputError(f"Witness without xml:id at line {node.sourceline}.")
                self.witnesses[ident] = {"label": plain("".join(node.itertext())), "source": self.where(node)}
        if not self.witnesses:
            raise InputError("No witness declarations. Supply a listWit with witness xml:id values.")
        self.issues = []
        self.apps = {}
        self.candidates = {}
        self.support = {}
        self.derived = {}
        self.app_ids = {}
        for node in self.root.iter():
            tag = name(node)
            if tag == "app" and (node.get("from") or node.get("to") or
                                 any(name(parent) in {"standOff","listApp"} for parent in node.iterancestors())):
                raise InputError(f"Linked or detached apparatus at line {node.sourceline}.")
            if tag in {"witStart","witEnd","lacunaStart","lacunaEnd"}:
                raise InputError(f"Fragment boundary {tag} at line {node.sourceline} requires a coverage-aware edition.")
        for node in self.text.iter(TEI + "app"):
            if any(name(p) in SKIP for p in node.iterancestors()):
                continue
            key = node.get(ID) or f"@{len(self.apps)+1}"
            self.apps[key] = node
            self.app_ids[node] = key
            self.candidates[node] = list(choices(node))
            if not self.candidates[node]:
                self.issue("empty-apparatus", node, locus=key)
            for candidate in self.candidates[node]:
                self.support[candidate] = self.expand(candidate, key)
        # Work from innermost out. An unqualified enclosing reading may contain
        # explicitly attributed subreadings. Preserve that evidential distinction.
        for app in reversed(list(self.apps.values())):
            for cand in self.candidates[app]:
                if not cand.get("wit"):
                    descendants = set()

                    def collect(nested):
                        for child in self.candidates[nested]:
                            descendants.update(self.support[child] | self.derived.get(child, set()))
                        return ""

                    # Walk the same editorial choices as the text renderer. Its
                    # app callback visits the first active apparatus on each path.
                    self.render(cand, collect)
                    self.derived[cand] = descendants

    def where(self, node):
        return {"path": self.tree.getelementpath(node), "line": node.sourceline, "xml_id": node.get(ID)}

    def issue(self, code, node, **fields):
        self.issues.append({"code": code, "source": self.where(node), **fields})

    def expand(self, node, locus):
        members = set()
        for token in dict.fromkeys(node.get("wit","").split()):
            key = token.removeprefix("#")
            if token.startswith("#") and key in self.witnesses:
                members.add(key)
            elif token.startswith("#") and key in self.groups:
                members.update(self.groups[key])
            else:
                self.issue("unknown-witness", node, locus=locus, reference=token)
        return members

    def select(self, app, witness, policy):
        readings = self.candidates[app]
        matches = [r for r in readings if witness in self.support[r] or witness in self.derived.get(r, ())]
        if len(matches) > 1:
            return "ambiguous", matches
        if matches:
            return ("explicit" if witness in self.support[matches[0]] else "nested"), matches
        if policy == "negative":
            base = [r for r in readings if name(r) == "lem" and r.getparent() is app and
                    "wit" not in r.attrib and not self.derived.get(r)]
            if base:
                return ("implicit-lemma" if len(base) == 1 else "ambiguous"), base
        return "missing", []

    def describe(self, candidate):
        return {"kind": name(candidate), "source": self.where(candidate),
                "attributes": {ET.QName(k).localname:v for k,v in candidate.attrib.items()},
                "groups": [self.where(p) for p in candidate.iterancestors(TEI+"rdgGrp")],
                "members": sorted(self.support[candidate]),
                "nested_members": sorted(self.derived.get(candidate, ())),
                "content": plain(self.render(candidate, None))}

    def render(self, node, choose):
        tag = name(node)
        if tag in SKIP or not tag:
            return ""
        if tag == "app":
            return choose(node) if choose else f"⟦app:{self.app_ids[node]}⟧"
        if tag == "choice":
            elements = [c for c in node if name(c)]
            if not elements:
                return ""
            selected = next((c for c in elements if name(c) in {"orig","sic","abbr"}), elements[0])
            return self.render(selected, choose)
        if tag == "lb":
            return "" if node.get("break") == "no" else BREAK
        if tag == "gap":
            return "⟦gap⟧"
        if tag == "g" and not len(node) and not node.text:
            return f"⟦glyph:{node.get('ref','?')}⟧"
        content = [node.text or ""]
        for child in node:
            content.append(self.render(child, choose))
            content.append(child.tail or "")
        result = "".join(content)
        return BREAK + result + BREAK if tag in BLOCK else result

    def report(self, witnesses, policy):
        issues = list(self.issues)
        rows = {}
        for key, app in self.apps.items():
            rows[app] = {"locus":key, "source":self.where(app),
                         "context":[{"element": name(p), "n":p.get("n"), "xml_id":p.get(ID)}
                                    for p in reversed(list(app.iterancestors())) if p.get("n") or p.get(ID)],
                         "candidates":[self.describe(r) for r in self.candidates[app]],
                         "cells":{w:{"status":"inactive","text":None,"selected":None} for w in witnesses}}
        texts = {}
        for witness in witnesses:
            def choose(app):
                key = self.app_ids[app]
                status, match = self.select(app, witness, policy)
                cell = rows[app]["cells"][witness]
                if len(match) == 1:
                    chosen = match[0]
                    content = self.render(chosen, choose)
                    cell.update(status="omission" if not plain(content) and status=="explicit" else status,
                                text=plain(content), selected=self.where(chosen))
                else:
                    content = f"⟦{status}:{key}⟧"
                    cell.update(status=status, text=content)
                    issues.append({"code":status, "locus":key, "witness":witness,
                                   "source":self.where(app),"candidates":[self.where(r) for r in match]})
                return content
            texts[witness] = plain(self.render(self.text, choose))
        return {"schema":"variant-folio/1", "version":VERSION, "source":self.source,
                "policy":policy, "witnesses":{w:self.witnesses[w] for w in witnesses},
                "texts":texts, "matrix":list(rows.values()), "diagnostics":issues}


def pair_comparison(report, witnesses):
    left, right = witnesses
    unresolved = {w: [] for w in witnesses}
    for diagnostic in report["diagnostics"]:
        w = diagnostic.get("witness")
        if w in unresolved and diagnostic["code"] in {"missing", "ambiguous"}:
            unresolved[w].append(diagnostic["source"]["path"])

    def incomplete(cell, witness):
        if cell["status"] in {"missing", "ambiguous"}:
            return True
        if cell["selected"] is None:
            return False
        prefix = cell["selected"]["path"] + "/"
        return any(path.startswith(prefix) for path in unresolved[witness])

    rows = []
    counts = dict(agreement=0, variant=0, unresolved=0, inactive=0)
    for locus in report["matrix"]:
        a, b = (locus["cells"][w] for w in witnesses)
        if "inactive" in {a["status"], b["status"]}:
            classification = "inactive"
        elif incomplete(a, left) or incomplete(b, right):
            classification = "unresolved"
        elif a["text"] == b["text"]:
            classification = "agreement"
        else:
            classification = "variant"
        counts[classification] += 1
        rows.append({"locus": locus["locus"], "source": locus["source"],
                     "class": classification, "left": a, "right": b})
    return {"schema": "variant-folio/compare-1", "source": report["source"],
            "witnesses": witnesses, "policy": report["policy"],
            "counts": counts, "rows": rows, "diagnostics": report["diagnostics"]}


def output_table(report, witnesses):
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    columns = [s for w in witnesses for s in (w, w+".status")]
    writer.writerow(["locus","line","path", *columns])
    for row in report["matrix"]:
        cells = [part for w in witnesses for part in (row["cells"][w]["text"],row["cells"][w]["status"])]
        writer.writerow([row["locus"],row["source"]["line"],row["source"]["path"], *cells])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version",action="version",version=VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("witnesses","read","table","audit","compare"):
        p = sub.add_parser(cmd, help={"witnesses":"list witness IDs and descriptions","read":"render one witness",
                                     "table":"export the aligned locus matrix as TSV","audit":"emit full evidence as JSON",
                                     "compare":"compare two witness layers with coverage and source locations"}[cmd])
        p.add_argument("file", type=Path)
        if cmd == "compare":
            p.add_argument("witness", nargs=2, metavar="ID")
        if cmd == "read":
            p.add_argument("witness", metavar="ID")
        if cmd in {"table","audit"}:
            p.add_argument("-w","--witness",action="append",help="include this witness (repeatable)")
        if cmd != "witnesses":
            p.add_argument("--policy",choices=["positive","negative"],default="positive")
            p.add_argument("--strict",action="store_true",help="emit output, then exit 1 on diagnostics")
    args = parser.parse_args()
    try:
        edition = Edition(args.file)
        if args.command == "witnesses":
            writer = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
            writer.writerow(["witness","description"])
            writer.writerows((k,v["label"]) for k,v in edition.witnesses.items())
            return 0
        witnesses = ([args.witness] if args.command == "read" else args.witness) or list(edition.witnesses)
        witnesses = list(dict.fromkeys(witnesses))
        if args.command == "compare" and len(witnesses) != 2:
            raise InputError("Select two distinct witness IDs.")
        for w in witnesses:
            if w not in edition.witnesses:
                raise InputError(f"Unknown witness {w!r}. Available: {', '.join(edition.witnesses)}")
        report = edition.report(witnesses, args.policy)
        if args.command in {"audit", "compare"}:
            result = pair_comparison(report, witnesses) if args.command == "compare" else report
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            if args.command == "read":
                print(report["texts"][witnesses[0]])
            else:
                output_table(report,witnesses)
            for issue in report["diagnostics"]:
                print(f"{issue['code']} line {issue['source']['line']} {issue.get('locus','')} "
                      f"{issue.get('witness',issue.get('reference',''))}",file=sys.stderr)
        return int(args.strict and bool(report["diagnostics"]))
    except (InputError, OSError, ET.XMLSyntaxError) as exc:
        print(f"variant-folio: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
