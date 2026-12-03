"""Audit the publisher's ONIX sales rights for the requested countries."""
import argparse
import csv
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from xml.etree.ElementTree import ParseError

from model import audit_xml, link_references, markets


HERE = Path(__file__).resolve().parent
DATA_BEGIN = '<script type="application/json" id="audit-data">'
DATA_END = '</script><!-- end audit-data -->'


def sheet_cell(value):
    # Spreadsheet applications may interpret editor-controlled record identifiers as formulas.
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def csv_text(rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["input", "product", "RecordReference", "country", "status", "evidence",
                     "review_notes", "product_restrictions", "needs_action", "action_reasons", "explanation", "reference_occurrences"])
    for row in rows:
        evidence = []
        for statement in row["statements"]:
            evidence.append(f"{statement['path']} {statement['raw_type']} {statement['type_label']} [{statement['scope']}] "
                            + statement["reason"])
        writer.writerow([sheet_cell(row["file"]), row["product"], sheet_cell(row["record_reference"]),
                         row["country"], row["status"], " | ".join(evidence), " | ".join(row["issues"]),
                         " | ".join(row["restrictions"]), str(row["needs_action"]).lower(),
                         " | ".join(row["action_reasons"]), row["explanation"],
                         json.dumps(row["reference_occurrences"], ensure_ascii=False)])
    return output.getvalue()


def html_text(rows):
    template = (HERE / "report.html").read_text(encoding="utf-8")
    before, data = template.split(DATA_BEGIN, 1)
    _, after = data.split(DATA_END, 1)
    payload = json.dumps(rows, ensure_ascii=False).replace("&", "\\u0026").replace("<", "\\u003c")
    return before + DATA_BEGIN + payload + DATA_END + after


def write_reports(out, rows):
    outputs = {"audit.json": json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
               "markets.csv": csv_text(rows), "review.html": html_text(rows)}
    out.mkdir(parents=True, exist_ok=True)
    if any((out / name).is_dir() for name in outputs):
        raise ValueError("a report path is occupied by a directory")
    with TemporaryDirectory(dir=out) as tmp:
        for name, body in outputs.items():
            (Path(tmp) / name).write_bytes(body.encode("utf-8"))
        for name in outputs:
            (Path(tmp) / name).replace(out / name)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit", help="review one or more ONIX XML files")
    audit.add_argument("xml", type=Path, nargs="+")
    audit.add_argument("--countries", required=True, help="comma- or space-separated ISO country codes")
    audit.add_argument("--out", type=Path, required=True)
    demo = commands.add_parser("demo", help="review the bundled example catalogue")
    demo.add_argument("--countries", default="CA,US,GB,DE")
    demo.add_argument("--out", type=Path, default=Path("review-output"))
    args = parser.parse_args(argv)
    try:
        countries = markets(args.countries)
        inputs = args.xml if args.command == "audit" else sorted((HERE / "examples").glob("*.xml"))
        if not inputs:
            raise ValueError("No XML files found")
        rows = []
        seen = set()
        for file in inputs:
            location = file.resolve()
            if location in seen:
                continue
            seen.add(location)
            try:
                rows.extend(audit_xml(file.read_bytes(), countries, str(file)))
            except (OSError, ValueError, ParseError) as exc:
                raise ValueError(f"{file}: {exc}") from exc
        write_reports(args.out, link_references(rows))
    except (OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    print(f"{len(rows)} product/country rows. Open {args.out / 'review.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
