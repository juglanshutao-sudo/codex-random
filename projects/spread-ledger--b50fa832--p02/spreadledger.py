#!/usr/bin/env python3
"""Build an issue-level METS delivery ledger and optional physical crosswalk."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from xml.etree.ElementTree import ParseError

from mets import read_issue
from reconcile import read_sheet, reconcile_issue, FIELDS
from report import render


def write_ledger(mets, sheet, out, asset_dir=None):
    issue = read_issue(mets, asset_dir)
    rows = []
    if sheet:
        rows, issue["mappings"] = reconcile_issue(read_sheet(sheet), issue["pages"])
    issue["collation"] = rows
    if out.exists():
        raise ValueError("output directory already exists; choose a fresh path")
    out.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".spreadledger-", dir=out.parent))
    try:
        with (stage/"inventory.json").open("w", encoding="utf-8") as f:
            json.dump(issue, f, indent=2, ensure_ascii=False)
            f.write("\n")
        columns = [*FIELDS, "status","may_be_unmatched","candidate_count","delivery_position","div_id",
                   "dmd_ids","delivery_section","printed_label","declared_order","mods_sequence","delivery_reel",
                   "delivery_frame","file_ids","assets","logical","reasons","delivery_issues"]
        with (stage/"crosswalk.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            for row in rows:
                for pos in row["positions"] or [None]:
                    page = issue["pages"][pos-1] if pos else {}
                    data = {k:row[k] for k in (*FIELDS, "status", "may_be_unmatched")}
                    data.update(candidate_count=len(row["positions"]), delivery_position=pos or "", div_id=page.get("div_id",""),
                                delivery_section=page.get("section",""), printed_label=page.get("label",""),
                                declared_order=page.get("order",""), mods_sequence=page.get("sequence",""),
                                delivery_reel=page.get("reel",""), delivery_frame=page.get("frame",""),
                                reasons=json.dumps(row["reasons"],ensure_ascii=False))
                    for k in ("file_ids","dmd_ids","assets","logical","delivery_issues"):
                        data[k] = json.dumps(page.get("issues" if k == "delivery_issues" else k, []),ensure_ascii=False)
                    writer.writerow(data)
        (stage/"review.html").write_text(render(issue,rows),encoding="utf-8")
        os.rename(stage, out)
    finally:
        if stage.exists():
            shutil.rmtree(stage)
    return issue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mets",type=Path,help="issue METS XML")
    parser.add_argument("--collation",type=Path,help="UTF-8 physical record CSV")
    parser.add_argument("--asset-dir",type=Path,help="issue directory for checking local FLocat paths")
    parser.add_argument("--out",required=True,type=Path,help="fresh output directory")
    a = parser.parse_args()
    try:
        issue = write_ledger(a.mets,a.collation,a.out,a.asset_dir)
    except (OSError,ValueError,csv.Error,ParseError) as err:
        parser.exit(2, f"spreadledger: {err}\n")
    print(f"{len(issue['pages'])} delivery positions; {len(issue['files'])} file records; "
          f"{len(issue['notices'])} issue notices. Open {a.out/'review.html'}")


if __name__ == "__main__":
    main()
