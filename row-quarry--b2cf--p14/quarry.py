#!/usr/bin/env python3
"""Solve a pitch/interval template or turn a selected candidate into a duet."""
import argparse
import json
from pathlib import Path
import tempfile
import wave

from comparison import compare, comparison_table
from readback import verify
from recipe import load_recipe, search
from score import arrange, write_midi, write_wave


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def compose(spec, result, index, dest):
    if not 1 <= index <= len(result["candidates"]):
        raise ValueError(f'candidate {index} unavailable; {len(result["candidates"])} found, stop={result["status"]}')
    dest = Path(dest)
    if dest.exists():
        raise ValueError(f"output already exists: {dest}; choose a new folder")
    score = arrange(spec,result["candidates"][index-1]["row"])
    score["candidate"] = index
    # Build and validate in a sibling staging folder. Reserve the final name
    # exclusively before publishing files, so concurrent takes cannot overwrite.
    with tempfile.TemporaryDirectory(prefix=".rq-",dir=dest.parent) as temp:
        tmp = Path(temp)
        for name,data in (("recipe",spec),("score",score),("search",result)):
            (tmp/(name+".json")).write_text(dump(data),encoding="utf8")
        write_midi(tmp/"duet.mid",score)
        write_wave(tmp/"duet.wav",score)
        report = verify(tmp)
        dest.mkdir()
        written = []
        try:
            for source in sorted(tmp.iterdir()):
                target = dest/source.name
                source.rename(target)
                written.append(target)
        except OSError:
            for target in written:
                target.unlink()
            dest.rmdir()
            raise
    return dict(folder=str(dest),candidate=index,row=score["row"],seconds=report["seconds"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    find = sub.add_parser("search",help="list candidate rows, intervals and orbit sizes as JSON")
    find.add_argument("recipe")
    view = sub.add_parser("compare",help="compare candidates by the contour of a performed phrase")
    view.add_argument("recipe")
    view.add_argument("--section",type=int,default=1,help="phrase number, starting at 1")
    view.add_argument("--part",choices=("upper","lower"),default="upper")
    view.add_argument("--json",action="store_true",help="include actual MIDI pitches and signed steps")
    make = sub.add_parser("compose",help="render a candidate to a new folder")
    make.add_argument("recipe")
    make.add_argument("folder")
    make.add_argument("--pick",type=int,default=1,help="candidate number, starting at 1")
    check = sub.add_parser("verify",help="decode the actual MIDI and measure the WAV pitches")
    check.add_argument("folder")
    args = parser.parse_args()
    try:
        if args.command == "verify":
            result = verify(args.folder)
        else:
            spec = load_recipe(args.recipe)
            result = search(spec)
            if args.command == "compose":
                result = compose(spec,result,args.pick,args.folder)
            elif args.command == "compare":
                result = compare(spec,result,args.section,args.part)
                if not args.json:
                    print(comparison_table(result))
                    return
        print(dump(result),end="")
    except (ValueError,OSError,KeyError,IndexError,EOFError,TypeError,wave.Error) as error:
        parser.exit(2,f"row-quarry: {error}\n")


if __name__ == "__main__":
    main()
