#!/usr/bin/env python3
"""Audit a Standard MIDI File for key releases and CC64-extended notes."""
import argparse
import csv
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from ledger import analyze
from smf import MidiError

FIELDS = ("id", "port", "channel", "pitch", "velocity", "key_ms", "sounding_ms", "tail_ms",
          "observed_ms", "end_reason", "pairing", "onset", "release", "pedal", "end")


def svg_report(report, out):
    notes, events = report["notes"], report["events"]
    final_ms = max(events[e]["ms"] for e in report["eof_events"])
    height = 148 + len(notes) * 25
    def x(t):
        return 175 + 615 * t / max(1, final_ms)
    print(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1050 {height}" width="1050" height="{height}">', file=out)
    print('''<title>Pedal Ledger — MIDI release timeline</title>
<desc>Blue lines show keys held, orange lines show pedal tails. A question mark marks an unresolved endpoint.</desc>
<style>text{font:13px monospace;fill:#112938}.title{font:bold 25px sans-serif}.sub{font:15px sans-serif}</style>
<rect width="100%" height="100%" fill="#fcfbf6"/>
<text x="26" y="40" class="title">Pedal Ledger</text>
<text x="26" y="68" class="sub">Key held (blue) · CC64 tail (orange) · ? open at file end</text>''', file=out)
    for i in range(5):
        ms = final_ms * i / 4
        print(f'<path d="M{x(ms):.2f} 104V{height-16}" stroke="#cdd7d6"/>'
              f'<text x="{x(ms):.2f}" y="99" text-anchor="middle">{ms/1000:.2f}s</text>', file=out)
    for i, n in enumerate(notes):
        y = 131 + i * 25
        a = x(events[n["onset"]]["ms"])
        b = x(events[n["release"]]["ms"] if n["release"] else final_ms)
        c = x(events[n["end"]]["ms"] if n["end"] else final_ms)
        print(f'<g><title>{escape(str(dict((k,n[k]) for k in ("onset","release","pedal","end","alternate"))))}</title>'
              f'<text x="26" y="{y+4}">#{n["id"]} P{n["port"]}/C{n["channel"]} N{n["pitch"]}</text>'
              f'<path d="M{a:.2f} {y}H{b:.2f}" stroke="#1a6582" stroke-width="7"/>'
              f'<path d="M{b:.2f} {y}H{c:.2f}" stroke="#b45a19" stroke-width="7"/>'
              f'<text x="806" y="{y+4}">{n["end"] or "?"} {n["end_reason"]}{" *" if n["alternate"] else ""}</text></g>', file=out)
    print('</svg>', file=out)


def write(report, fmt, out):
    if fmt == "json":
        json.dump(report, out, indent=2)
        print(file=out)
    elif fmt == "csv":
        alt_fields = ("alt_end", "alt_key_ms", "alt_sounding_ms", "alt_end_reason")
        writer = csv.DictWriter(out, (*FIELDS, "order_sensitive", *alt_fields),
                                extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in report["notes"]:
            alternate = row["alternate"] or {}
            other = {k: alternate.get(k[4:]) for k in alt_fields}
            writer.writerow({**row, **other, "order_sensitive": bool(alternate)})
    elif fmt == "svg":
        svg_report(report, out)
    else:
        print(f'SMF {report["format"]} · {report["tracks"]} tracks · {report["ppqn"]} PPQN', file=out)
        print("  # port/ch note     key ms   sound ms   tail ms   evidence (on / key up / pedal down / end)", file=out)
        for n in report["notes"]:
            def ms(k):
                return "?" if n[k] is None else f'{n[k]:.2f}'
            refs = " / ".join(n[k] or "—" for k in ("onset","release","pedal","end"))
            print(f'{n["id"]:3} {n["port"]:3}/{n["channel"]:<2} {n["pitch"]:4} {ms("key_ms"):10}'
                  f' {ms("sounding_ms"):10} {ms("tail_ms"):9}   {refs} [{n["end_reason"]}]', file=out)
            if n["alternate"]:
                alt = n["alternate"]
                print(f'    ↳ reverse track order: key={alt["key_ms"]} ms, sounding={alt["sounding_ms"]} ms, '
                      f'end={alt["end"]} [{alt["end_reason"]}]', file=out)
        for w in report["warnings"]:
            print("! " + " ".join(f"{k}={v}" for k,v in w.items()), file=out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="standard format 0 or 1 .mid")
    parser.add_argument("-f", "--format", choices=("text","json","csv","svg"), default="text")
    args = parser.parse_args()
    try:
        write(analyze(args.input.read_bytes()), args.format, sys.stdout)
    except (MidiError, OSError) as exc:
        parser.exit(2, f"pedal-ledger: {exc}\n")


if __name__ == "__main__":
    main()
