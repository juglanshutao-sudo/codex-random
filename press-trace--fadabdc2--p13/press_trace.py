"""Compile a score to JSON, vector stage plates and a print booklet, or call a count."""
import argparse
import json
import os
from pathlib import Path
import tempfile
from decimal import Decimal, InvalidOperation
from html import escape
from math import ceil

from blocking import analyze, load_score, number, position, tracks
from sheet import CALL_ROWS, call_plate, plate
from calls import route_calls
from print_packet import render_pdf


def compile_score(score, dest, pdf=False):
    if dest.exists():
        raise ValueError("output already exists; choose a fresh packet directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    report = analyze(score)
    groups = ceil(len(score.cast)/8)
    calls = {name: route_calls(score,name) for name in score.cast}
    map_pages = groups * len(report["transitions"])
    total = map_pages + sum(ceil(len(rows)/CALL_ROWS) for rows in calls.values())
    with tempfile.TemporaryDirectory(prefix=".press-trace-", dir=dest.parent) as temp:
        packet = Path(temp) / "packet"
        packet.mkdir()
        pages = []
        sources = []
        for i, transition in enumerate(report["transitions"]):
            for group in range(groups):
                page = len(pages)+1
                svg = plate(score, i, transition, group, page, total)
                sources.append(packet/f"plate-{page:03d}.svg")
                sources[-1].write_text(svg, encoding="utf-8")
                pages.append(svg)
        for slot,(name,rows) in enumerate(calls.items(),start=1):
            parts = ceil(len(rows)/CALL_ROWS)
            for index in range(parts):
                page = len(pages)+1
                batch = rows[index*CALL_ROWS:(index+1)*CALL_ROWS]
                svg = call_plate(score,name,batch,index+1,parts,page,total)
                sources.append(packet/f"calls-{slot:02d}-{index+1:03d}.svg")
                sources[-1].write_text(svg,encoding="utf-8")
                pages.append(svg)
        if pdf:
            render_pdf(sources, packet/"booklet.pdf")
        (packet/"report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        style = """@page{size:A4 landscape;margin:0}*{box-sizing:border-box}body{margin:0;background:#deded8}
        main{max-width:1200px;margin:auto}svg{width:100%;height:auto;display:block;margin:8px auto}
        @media print{main{max-width:none}svg{margin:0;width:297mm;height:210mm;break-after:page}svg:last-child{break-after:auto}}"""
        book = (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                f'<title>{escape(score.title)} | Press Trace</title><style>{style}</style><main>{"".join(pages)}</main></html>')
        (packet/"booklet.html").write_text(book, encoding="utf-8")
        os.rename(packet, dest)
    hits = sum(t["below_pairs"] for t in report["transitions"])
    return f"{score.title} · {map_pages} map(s) + {total-map_pages} call sheet(s) · {hits} pair-transition alert(s) · {dest}"


def rehearsal(score, t):
    if not score.pictures[0].count <= t <= score.pictures[-1].count:
        raise ValueError("requested count outside score")
    for a,b in zip(score.pictures,score.pictures[1:]):
        if t <= b.count:
            trace = tracks(a,b)
            return {name:list(map(float,position(trace[name],t))) for name in score.cast}


def decimal_argument(token):
    try:
        return Decimal(token)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("expected a decimal count") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    out = sub.add_parser("compile", help="compile one score to a fresh output folder")
    out.add_argument("score",type=Path)
    out.add_argument("output",type=Path)
    out.add_argument("--pdf",action="store_true",help="include a printable booklet.pdf (Inkscape + PyMuPDF)")
    play = sub.add_parser("rehearse", help="return all positions at a count or at regular intervals")
    cues = sub.add_parser("calls",help="list the exact authored cues and incoming travel for one performer")
    cues.add_argument("score", type=Path)
    cues.add_argument("performer", help="performer name as written in cast")
    play.add_argument("score",type=Path)
    mode = play.add_mutually_exclusive_group(required=True)
    mode.add_argument("--count",type=decimal_argument)
    mode.add_argument("--step",type=decimal_argument)
    args = parser.parse_args()
    try:
        score = load_score(args.score)
        if args.action == "compile":
            print(compile_score(score,args.output,args.pdf))
        elif args.action == "calls":
            for row in route_calls(score,args.performer):
                print(json.dumps(row,ensure_ascii=False))
        elif args.count is not None:
            t = number(args.count,"count")
            print(json.dumps({"count":float(t),"positions_m":rehearsal(score,t)}, ensure_ascii=False))
        else:
            step = number(args.step,"step")
            start, end = score.pictures[0].count, score.pictures[-1].count
            if step <= 0 or (end-start)/step > 100000:
                raise ValueError("step must be positive and yield at most 100001 frames")
            count = start
            while count < end:
                print(json.dumps({"count":float(count),"positions_m":rehearsal(score,count)},ensure_ascii=False))
                count += step
            print(json.dumps({"count":float(end),"positions_m":rehearsal(score,end)},ensure_ascii=False))
    except (ValueError,OSError) as exc:
        parser.exit(2,f"press-trace: {exc}\n")


if __name__ == "__main__":
    main()
