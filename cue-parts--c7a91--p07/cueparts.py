#!/usr/bin/env python3
"""Create a printable, self-contained actor's part and a structured cue manifest."""
import argparse
from html import escape
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from part_model import make_part, read_play


def e(value):
    return escape(str(value), quote=True)


def locator(source):
    return f"Speech {source['speech']} · {e(source['id'])}"


def render(part):
    css = Path(__file__).with_name("layout.css").read_text(encoding="utf-8")
    scenes = part["scenes"]
    role_names = " + ".join(e(v) for v in part["roles"].values())
    units = str(part["cue_units"])
    if "max_cue_units" in part:
        units += f'–{part["max_cue_units"]}'
    nav = " ".join(f'<a href="#s{s["number"]}" aria-label="Section {s["number"]}">{s["number"]:02}</a>'
                   for s in scenes)
    articles, notes = [], []
    for scene in scenes:
        seq = scene["number"]
        cards = []
        for card in scene["parts"]:
            index = f"s{seq}p{card['speech']}"
            cue = card["cue"]
            if cue:
                prompt = (f'<span class="cuetext">… {e(cue["text"])}</span>'
                          f'<span class="ref">{e(cue["speaker"])} · {locator(cue)}</span>')
            else:
                prompt = '<span class="cuetext">Opening</span>'
            if card["also_at"]:
                prompt += f'<a class="flag" href="#note-{index}">Repeated cue details</a>'
                others = ", ".join(f'{locator(s)} ({e(s["speaker"])})' for s in card["also_at"])
                notes.append(f'<dt id="note-{index}"><a href="#{index}">Section {seq:02} · {locator(card)}</a>'
                             f' · “… {e(cue["text"])}”</dt><dd>Take {locator(cue)} ({e(cue["speaker"])}). '
                             f'Also heard at {others}.</dd>')
            directions = "".join(f'<p class="actions">[{e(text)}]</p>' for text in card["directions"])
            lines = []
            for line in card["lines"]:
                fragments = "".join(e(f["text"]) if f["kind"] == "text"
                                    else f'<span class="stage">[{e(f["text"])}]</span>' for f in line)
                lines.append(f'<p class="line">{fragments}</p>')
            cards.append(f'<article class="card" id="{index}"><div class="prompt"><div class="source">Listen for</div>'
                         f'<div>{prompt}</div></div>{directions}<div class="response"><p class="voice">'
                         f'{e(card["speaker"])} · {locator(card)}</p>{"".join(lines)}</div></article>')
        articles.append(f'<section class="scene" id="s{seq}"><div class="scenehead"><div class="sub">'
                        f'Section {seq:02}</div><h2>{e(scene["title"])}</h2></div>{"".join(cards)}</section>')
    note_section = ('<section class="notes" id="repeats"><h2>Repeated cues</h2><dl>' + "".join(notes)
                    + '</dl></section>') if notes else ""
    if notes:
        nav += ' <a href="#repeats">Repeated cues</a>'
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" '
            f'content="width=device-width,initial-scale=1"><title>{role_names} · {e(part["title"])}</title>'
            f'<style>{css}</style></head><body><main><header><div class="top"><span class="edition">'
            f'Actor’s rehearsal part</span><button type="button" onclick="window.print()">Print / Save PDF</button></div>'
            f'<h1>{role_names}</h1><p class="byline">{e(part["title"])}</p><div class="toolbar"><p class="guide">'
            f'{units}-unit cues · Directions in brackets</p><nav aria-label="Sections">{nav}</nav></div>'
            f'</header>{"".join(articles)}{note_section}<footer>{e(part["title"])} · {role_names}</footer></main></body></html>\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    cast = subs.add_parser("cast", help="list local cast IDs and displayed names")
    cast.add_argument("source", type=Path)
    build = subs.add_parser("build", help="export a rehearsal part into a new directory")
    build.add_argument("source", type=Path)
    build.add_argument("--role", required=True, action="append", help="local actor ID; repeat for doubling")
    build.add_argument("--cue", type=int, default=3, metavar="N", help="spoken units in each cue (1–32, default 3)")
    build.add_argument("--extend-cues", type=int, metavar="MAX", help="extend repeated cues up to MAX words to distinguish entrances")
    build.add_argument("--out", type=Path, required=True, help="a new directory under an existing parent")
    args = parser.parse_args(argv)
    try:
        play = read_play(args.source)
        if args.command == "cast":
            for rid, label in play[1].items():
                print(f"{rid}\t{label}")
            return 0
        part = make_part(play, args.role, args.cue, args.extend_cues)
        if args.out.exists():
            raise ValueError(f"output path already exists: {args.out}")
        manifest = json.dumps(part, ensure_ascii=False, indent=2) + "\n"
        html = render(part)
        with tempfile.TemporaryDirectory(prefix=".cueparts-", dir=args.out.parent) as temp:
            bundle = Path(temp) / "bundle"
            bundle.mkdir()
            (bundle / "part.html").write_text(html, encoding="utf-8")
            (bundle / "cues.json").write_text(manifest, encoding="utf-8")
            bundle.rename(args.out)
        n = sum(len(s["parts"]) for s in part["scenes"])
        print(f"{n} entries across {len(part['scenes'])} sections; {args.out}/part.html")
        return 0
    except (ValueError, OSError, ET.ParseError, RecursionError) as error:
        parser.exit(2, f"cueparts: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
