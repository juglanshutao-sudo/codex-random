#!/usr/bin/env python3
"""Point a pair of original half-verses and publish a rehearsal copy."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from editions import audio, gabc, proof, readback
from underlay import HALVES, InputError, read_json, require, solve, tone_data, verse_data

ROOT = Path(__file__).resolve().parent


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def load(verse, tone_file):
    data = read_json(verse)
    lines, locks = verse_data(data)
    tone = tone_data(read_json(tone_file))
    fits = {h: solve(lines[h], locks[h], tone, h) for h in HALVES}
    return data, lines, locks, tone, fits


def options(state):
    _, lines, _, tone, fits = state
    result = [tone["name"]]
    for h in HALVES:
        for n, f in enumerate(fits[h], 1):
            anchors = ", ".join(f"#{i} {lines[h][i-1].text}" for i in f.accents)
            result.append(f"  {h} {n}/{len(fits[h])}   {anchors}   [weight {f.weight}]")
    return "\n".join(result)


def select(state, pick):
    _, lines, locks, _, fits = state
    if pick is None:
        require(all(len(fits[h]) == 1 for h in HALVES), "tied placements; give --pick MEDIANT,TERMINATION\n" + options(state))
        ids = [1, 1]
    else:
        parts = pick.split(",")
        require(len(parts)==2 and all(p.isascii() and p.isdigit() and len(p)<=3 for p in parts),
                "--pick expects two positive numbers, e.g. 1,2")
        ids = list(map(int, parts))
    result = {}
    for h, n in zip(HALVES, ids):
        require(1 <= n <= len(fits[h]), f"{h}: choice {n} outside 1..{len(fits[h])}")
        f = fits[h][n-1]
        result[h] = [{"i": i, "word": s.word, "text": s.text, "stress": s.stress, "role": r, "notes": p,
                      "lock": locks[h].get(i, {}).get("reason")} for i,(s,r,p) in
                     enumerate(zip(lines[h],f.roles,f.notes), 1)]
    return ids, result


def check(title, text, rows):
    actual_title, actual = readback(text)
    expected = {h: [(r["word"], r["text"], r["notes"]) for r in rows[h]] for h in HALVES}
    require(actual_title == title and actual == expected, "GABC differs from selected syllables, word boundaries or notes")


def publish(folder, state, pick):
    data, _, _, tone, _ = state
    ids, rows = select(state, pick)
    ledger = {"format": 1, "verse": data, "tone": tone, "choices": ids, "underlay": rows}
    score = gabc(data["title"], rows)
    check(data["title"], score, rows)
    target = Path(folder)
    require(not target.exists(), f"{target} already exists; choose a fresh output directory")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        build = Path(temp) / "edition"
        build.mkdir()
        (build/"score.gabc").write_text(score, encoding="utf-8")
        (build/"underlay.json").write_text(dump(ledger), encoding="utf-8")
        (build/"score.svg").write_text(proof(data["title"], tone["name"], rows), encoding="utf-8")
        audio(build/"practice.wav", rows)
        build.rename(target)
    print(f"{data['title']}  →  {target}  ({sum(map(len, rows.values()))} syllables)\n" + options(state))


def verify(folder):
    folder = Path(folder)
    ledger = read_json(folder/"underlay.json")
    require(isinstance(ledger, dict) and set(ledger)=={"format","verse","tone","choices","underlay"}
            and ledger["format"]==1, "unsupported edition ledger")
    lines, locks = verse_data(ledger["verse"])
    tone = tone_data(ledger["tone"])
    fits = {h: solve(lines[h],locks[h],tone,h) for h in HALVES}
    choices = ledger["choices"]
    require(isinstance(choices, list) and len(choices)==2 and all(type(i) is int for i in choices), "invalid edition choices")
    _, rows = select((ledger["verse"],lines,locks,tone,fits), ",".join(map(str,choices)))
    require(rows == ledger["underlay"], "ledger differs from recomputed verse and formula")
    check(ledger["verse"]["title"], (folder/"score.gabc").read_text(encoding="utf-8"), rows)
    print("Verified selected roles, text, word breaks, pitches and half boundaries.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    actions = p.add_subparsers(dest="action",required=True)
    for cmd in ("list","point","compare"):
        a = actions.add_parser(cmd, help={"list":"list tied optimal accent placements","point":"create a rehearsal edition",
                                         "compare":"show how two formulas assign the same syllables"}[cmd])
        a.add_argument("verse",type=Path)
        a.add_argument("--tone",type=Path,default=ROOT/"tones/river.json")
        if cmd != "list":
            a.add_argument("--pick",metavar="M,T", help="1-based choice numbers shown by list")
        if cmd == "point":
            a.add_argument("--out",required=True)
        if cmd == "compare":
            a.add_argument("--against",required=True,type=Path)
            a.add_argument("--against-pick",metavar="M,T")
    a = actions.add_parser("verify", help="recompute an edition and read its GABC")
    a.add_argument("edition",type=Path)
    args = p.parse_args()
    try:
        if args.action == "verify":
            verify(args.edition)
            return
        state = load(args.verse, args.tone)
        if args.action == "list":
            print(options(state))
        elif args.action == "point":
            publish(args.out,state,args.pick)
        else:
            other = load(args.verse,args.against)
            _, left = select(state,args.pick)
            _, right = select(other,args.against_pick)
            print(f"{state[3]['name']}  →  {other[3]['name']}")
            changes = 0
            for h in HALVES:
                for a,b in zip(left[h],right[h]):
                    if (a["role"],a["notes"]) != (b["role"],b["notes"]):
                        changes += 1
                        print(f"{h} #{a['i']:02} {a['text']:12} {a['role']}({a['notes']}) → {b['role']}({b['notes']})")
            print(f"{changes} changed syllable(s).")
    except (ValueError, OSError) as err:
        p.exit(2, f"pointer: {err}\n")


if __name__ == "__main__":
    main()
