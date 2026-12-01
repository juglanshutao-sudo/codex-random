"""Column Relay: read one logical newspaper article and retain its OCR citations."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

METS = "{http://www.loc.gov/METS/}"
HREF = "{http://www.w3.org/1999/xlink}href"
GROUP_TYPES = {"PARAGRAPH", "TITLE", "SUBTITLE", "CAPTION", "IMAGE", "HEADLINE", "BYLINE"}


def tag(element):
    return element.tag.rsplit("}", 1)[-1]


class SourceError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def parse_xml(path, name):
    try:
        data = path.read_bytes()
        return ET.fromstring(data), hashlib.sha256(data).hexdigest()
    except OSError as exc:
        raise SourceError("source_unreadable", f"Cannot read {name}: {exc.strerror}") from exc
    except ET.ParseError as exc:
        raise SourceError("malformed_xml", f"Invalid XML in {name}: {exc}") from exc


def local_file(folder, href):
    if href.startswith("file://./"):
        href = href[len("file://./"):]
    uri = urlsplit(href)
    name = Path(unquote(uri.path))
    if uri.scheme or uri.netloc or uri.query or uri.fragment or name.is_absolute():
        raise SourceError("unsupported_location", "Expected a relative local FLocat")
    path = (folder / name).resolve()
    if not path.is_relative_to(folder):
        raise SourceError("outside_package", "Referenced file is outside the METS package")
    return path


def ordered_children(div):
    children = [c for c in div if c.tag in (METS + "div", METS + "fptr")]
    values = [c.get("ORDER", "") for c in children]
    if values and all(re.fullmatch("[0-9]+", v) for v in values):
        numbers = list(map(int, values))
        if len(numbers) == len(set(numbers)):
            return [child for _, child in sorted(zip(numbers, children), key=lambda item: item[0])]
    return children


def read_line(line):
    tokens = [t for t in line if tag(t) in ("String", "SP", "HYP")]
    explicit_spacing = any(tag(t) == "SP" for t in tokens)
    text = ""
    count = 0
    for token in tokens:
        kind = tag(token)
        if kind == "SP":
            text += " "
        elif kind == "HYP":
            text += token.get("CONTENT", "-")
        else:
            if count and not explicit_spacing:
                text += " "
            text += token.get("CONTENT", "")
            count += 1
    return {"id": line.get("ID"), "text": text, "tokens": count}


class Alto:
    def __init__(self, path, name):
        root, self.digest = parse_xml(path, name)
        if tag(root) != "alto":
            raise SourceError("wrong_file_type", "Expected an ALTO document")
        self.unit = root.findtext(".//{*}MeasurementUnit")
        self.regions = defaultdict(list)
        for page in root.findall(".//{*}Page"):
            for node in page.iter():
                if node.get("ID"):
                    self.regions[node.get("ID")].append((page, node))

    def locate(self, region, image=False):
        matches = self.regions.get(region, [])
        if not matches:
            raise SourceError("missing_region", f"ALTO has no region with ID {region}")
        if len(matches) != 1:
            raise SourceError("ambiguous_region", f"ALTO repeats ID {region}")
        page, node = matches[0]
        if tag(node) not in {"TextBlock", "ComposedBlock", "TextLine", "Illustration", "GraphicalElement"}:
            raise SourceError("unsupported_region", f"Unsupported referenced ALTO element {tag(node)}")
        lines = [read_line(line) for line in node.iter() if tag(line) == "TextLine"]
        if not any(line["tokens"] for line in lines) and not (image or tag(node) in {"Illustration", "GraphicalElement"}):
            raise SourceError("empty_region", "Referenced text region contains no OCR strings")
        coords = [node.get(k) for k in ("HPOS", "VPOS", "WIDTH", "HEIGHT")]
        return {"alto_sha256": self.digest, "page_id": page.get("ID"),
                "page_number": page.get("PRINTED_IMG_NR") or page.get("PHYSICAL_IMG_NR"),
                "unit": self.unit, "bbox": coords if all(c is not None for c in coords) else None,
                "kind": tag(node), "lines": lines}


class Issue:
    def __init__(self, path):
        self.path = path.resolve()
        self.root, self.digest = parse_xml(self.path, path.name)
        if self.root.tag != METS + "mets":
            raise SourceError("wrong_file_type", "Expected a namespaced METS document")
        self.articles = defaultdict(list)
        self.files = defaultdict(list)
        self.physical = defaultdict(list)
        self.cache = {}
        for file in self.root.findall(f"{METS}fileSec//{METS}file"):
            self.files[file.get("ID")].append(file)
        for smap in self.root.findall(METS + "structMap"):
            for div in smap.iter(METS + "div"):
                kind = smap.get("TYPE", "").upper()
                if kind == "LOGICAL" and div.get("TYPE", "").upper() == "ARTICLE":
                    self.articles[div.get("ID")].append(div)
                elif kind == "PHYSICAL":
                    for ptr in div.findall(METS + "fptr"):
                        ids = {p.get("FILEID") for p in ptr.iter() if p.get("FILEID")}
                        for fid in ids:
                            self.physical[fid].append({"div": div.get("ID"), "label": div.get("ORDERLABEL"),
                                                       "order": div.get("ORDER")})

    def manifest(self):
        return [{"id": key, "label": div.get("LABEL"), "references": len(list(div.iter(METS + "area")))}
                for key, matches in self.articles.items() for div in matches]

    def source(self, file_id):
        entries = self.files.get(file_id, [])
        if len(entries) != 1:
            raise SourceError("missing_file_id" if not entries else "ambiguous_file_id",
                              "Expected exactly one file entry for FILEID")
        locations = [e.get(HREF) for e in entries[0].findall(METS + "FLocat") if e.get(HREF)]
        if len(locations) != 1:
            raise SourceError("ambiguous_location" if locations else "missing_location",
                              "Expected one xlink:href in FLocat")
        href = locations[0]
        if file_id not in self.cache:
            self.cache[file_id] = Alto(local_file(self.path.parent, href), href)
        return href, self.cache[file_id]

    def extract(self, article_id):
        matches = self.articles.get(article_id, [])
        if len(matches) != 1:
            raise SourceError("missing_article" if not matches else "ambiguous_article",
                              f"Expected exactly one ARTICLE with ID {article_id}")
        article = matches[0]
        report = {"schema": 1, "issue": self.root.get("OBJID") or self.path.name,
                  "mets_file": self.path.name, "mets_sha256": self.digest,
                  "article": article_id, "label": article.get("LABEL"), "segments": [], "errors": []}

        def visit(div, trail, grouping):
            kind = div.get("TYPE", "").upper()
            entry = {"id": div.get("ID"), "type": kind}
            trail = trail + [entry]
            if kind in GROUP_TYPES:
                grouping = None
                group_role = kind
            else:
                group_role = kind or "TEXT"
            segment = {"role": group_role, "div": entry["id"], "parts": []}
            if grouping is None and kind in GROUP_TYPES:
                grouping = segment

            for child in ordered_children(div):
                if child.tag == METS + "div":
                    if child.get("TYPE", "").upper() != "ARTICLE":
                        visit(child, trail, grouping)
                    continue
                target = grouping if grouping is not None else segment
                if not target["parts"]:
                    report["segments"].append(target)
                refs = list(child.iter(METS + "area")) or [child]
                for area in refs:
                    fid = area.get("FILEID") or child.get("FILEID")
                    region = area.get("BEGIN")
                    part = {"logical_path": trail, "file_id": fid, "region": region,
                            "physical_pages": self.physical.get(fid, [])}
                    target["parts"].append(part)
                    try:
                        if not region or not fid or area.get("BETYPE", "IDREF").upper() != "IDREF" or area.get("END") not in (None, region):
                            raise SourceError("unsupported_area", "Expected FILEID with a single IDREF BEGIN")
                        href, alto = self.source(fid)
                        part["href"] = href
                        part.update(alto.locate(region, any(p["type"] == "IMAGE" for p in trail)))
                    except (SourceError, ValueError) as exc:
                        code = exc.code if isinstance(exc, SourceError) else "invalid_location"
                        part["error"] = code
                        report["errors"].append({"code": code, "message": str(exc), "file_id": fid,
                                                 "region": region, "logical_path": trail})

        visit(article, [], None)
        if not report["segments"]:
            report["errors"].append({"code": "empty_article", "message": "ARTICLE contains no region pointers"})
        report["complete"] = not report["errors"]
        return report


def render(report):
    text = [f"{report['label'] or report['article']} [{report['article']}]", f"METS {report['mets_file']}"]
    for segment in report["segments"]:
        text.extend(["", f"[{segment['role']} {segment['div'] or ''}]".rstrip()])
        for part in segment["parts"]:
            text.append(f"[{part['file_id']}#{part['region']} · p. {part.get('page_number') or '?'}]")
            if "error" in part:
                text.append(f"[{part['error']}]")
            else:
                text.extend(line["text"] for line in part["lines"])
    return "\n".join(text) + "\n"


def dump(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def bundle(out, report):
    if out.exists():
        raise SourceError("output_exists", "Choose a new output directory")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "article"
        stage.mkdir()
        (stage / "article.json").write_text(dump(report), encoding="utf-8")
        (stage / "article.txt").write_text(render(report), encoding="utf-8")
        (stage / "errors.json").write_text(dump(report["errors"]), encoding="utf-8")
        stage.rename(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    ls = commands.add_parser("list", help="list logical articles and their METS identifiers")
    ls.add_argument("mets", type=Path)
    export = commands.add_parser("extract", help="save article.txt, article.json and errors.json")
    export.add_argument("mets", type=Path)
    export.add_argument("article_id")
    export.add_argument("--out", required=True, type=Path, help="new output directory")
    args = parser.parse_args(argv)
    try:
        issue = Issue(args.mets)
        if args.command == "list":
            print(dump(issue.manifest()), end="")
            return 0
        report = issue.extract(args.article_id)
        bundle(args.out, report)
        print(dump({"article": args.article_id, "complete": report["complete"],
                    "segments": len(report["segments"]), "errors": len(report["errors"])}), end="")
        return 0 if report["complete"] else 1
    except (SourceError, OSError) as exc:
        print(dump({"code": getattr(exc, "code", "io_error"), "message": str(exc)}), file=sys.stderr, end="")
        return 2


if __name__ == "__main__":
    sys.exit(main())
