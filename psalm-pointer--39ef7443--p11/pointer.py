#!/usr/bin/env python3
"""Point a pair of original half-verses and publish a rehearsal copy."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from drill import publish_drill
from editions import audio_bytes, gabc, proof, readback
from revision import revision_record, revise_state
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


def options(state, selected=None):
    _, lines, _, tone, fits = state
    result = [tone["name"]]
    for h in HALVES:
        for n, f in enumerate(fits[h], 1):
            if selected and selected[HALVES.index(h)] != n:
                continue
            anchors = ", ".join(f"#{i} {lines[h][i-1].text}" for i in f.accents)
            label = "selected " if selected else ""
            result.append(f"  {label}{h} {n}/{len(fits[h])}   {anchors}   [weight {f.weight}]")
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


def publish(folder, state, pick, history=None):
    data, _, _, tone, _ = state
    ids, rows = select(state, pick)
    ledger = {"format": 3, "verse": data, "tone": tone, "choices": ids, "underlay": rows, "revisions": history or []}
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
        (build/"practice.wav").write_bytes(audio_bytes(rows))
        (build/"verse.json").write_text(dump(data), encoding="utf-8")
        (build/"tone.json").write_text(dump(tone), encoding="utf-8")
        hashes = {f: digest((build/f).read_bytes()) for f in EDITION_FILES + SOURCE_FILES}
        (build/"manifest.json").write_text(dump(hashes), encoding="utf-8")
        build.rename(target)
    print(f"{data['title']}  →  {target}  ({sum(map(len, rows.values()))} syllables)\n" + options(state, ids))


EDITION_FILES = ("underlay.json","score.gabc","score.svg","practice.wav")
SOURCE_FILES = ("verse.json","tone.json")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def edition_data(folder):
    folder = Path(folder)
    for name in EDITION_FILES:
        require((folder/name).is_file(), f"{name}: missing edition file")
    try:
        ledger = read_json(folder/"underlay.json")
        require(isinstance(ledger, dict) and type(ledger.get("format")) is int
                and ledger["format"] in (1,2,3), "unsupported edition ledger")
        keys = {"format","verse","tone","choices","underlay"}
        if ledger["format"] == 3:
            keys.add("revisions")
        require(set(ledger)==keys, "unexpected ledger fields")
        if ledger["format"] == 3:
            require(isinstance(ledger["revisions"],list),"expected revision history")
            for event in ledger["revisions"]:
                require(isinstance(event,dict) and set(event)=={"half","previous","selected","reason","changes","parent_ledger_sha256"}
                        and event["half"] in HALVES and isinstance(event["reason"],str)
                        and all(isinstance(event[k],list) for k in ("changes","previous","selected")),
                        "invalid revision record")
                require(all(1<=len(event[k])<=2 and all(type(i) is int and 1<=i<=64 for i in event[k])
                            and event[k]==sorted(set(event[k])) for k in ("previous","selected"))
                        and isinstance(event["parent_ledger_sha256"],str) and len(event["parent_ledger_sha256"])==64,
                        "invalid revision accent positions or parent digest")
        lines, locks = verse_data(ledger["verse"])
        tone = tone_data(ledger["tone"])
        fits = {h: solve(lines[h],locks[h],tone,h) for h in HALVES}
        choices = ledger["choices"]
        require(isinstance(choices, list) and len(choices)==2 and all(type(i) is int for i in choices), "invalid edition choices")
        state = (ledger["verse"], lines, locks, tone, fits)
        _, rows = select(state, ",".join(map(str,choices)))
        require(rows == ledger["underlay"], "roles or notes differ from the verse and formula")
    except ValueError as err:
        raise InputError(f"underlay.json: {err}") from err

    files = EDITION_FILES
    if ledger["format"] == 3:
        files += SOURCE_FILES
        for name,key in zip(SOURCE_FILES,("verse","tone")):
            require((folder/name).is_file(),f"{name}: missing editable source")
            require((folder/name).read_bytes()==dump(ledger[key]).encode(),f"{name}: differs from edition ledger")
    if ledger["format"] >= 2 or (folder/"manifest.json").exists():
        require((folder/"manifest.json").is_file(), "manifest.json: missing edition manifest")
        try:
            hashes = read_json(folder/"manifest.json")
            require(isinstance(hashes,dict) and set(hashes)==set(files),"wrong set of artifact digests")
        except ValueError as err:
            raise InputError(f"manifest.json: {err}") from err
        for name in files:
            require(digest((folder/name).read_bytes()) == hashes[name], f"{name}: SHA-256 differs from manifest.json")
    title = ledger["verse"]["title"]
    try:
        check(title,(folder/"score.gabc").read_text(encoding="utf-8"),rows)
    except ValueError as err:
        raise InputError(f"score.gabc: {err}") from err
    require((folder/"score.svg").read_bytes() == proof(title,tone["name"],rows).encode(),
            "score.svg: differs from the selected underlay")
    require((folder/"practice.wav").read_bytes() == audio_bytes(rows),
            "practice.wav: differs from the selected underlay")
    return state, choices, rows, ledger.get("revisions",[])


def parent_digest(folder):
    return digest((Path(folder)/"underlay.json").read_bytes())


def verify(folder, parent=None):
    state, choices, rows, history = edition_data(folder)
    if parent is not None:
        require(history, "this edition has no recorded parent")
        event = history[-1]
        parent_state, parent_choices, old_rows, old_history = edition_data(parent)
        expected_state = revise_state(parent_state, parent_choices, old_rows, event["half"],event["selected"],event["reason"])
        _, expected_rows = select(expected_state,None)
        expected_event = revision_record(parent_digest(parent),old_rows,expected_rows,event["half"],event["reason"])
        require(expected_state[0]==state[0] and expected_state[3]==state[3] and expected_rows==rows
                and history==old_history+[expected_event], "revision does not reproduce from the supplied parent")
        print("Verified parent ledger and reproduced the editorial change.")
    print("Verified edition artifacts.\n" + options(state,choices))


def revise(args):
    state, choices, rows, history = edition_data(args.edition)
    updated = revise_state(state,choices,rows,args.half,args.accents,args.reason)
    _, new_rows = select(updated,None)
    event = revision_record(parent_digest(args.edition),rows,new_rows,args.half,args.reason)
    publish(args.out,updated,None,history+[event])
    for c in event["changes"]:
        print(f"  #{c['syllable']} {c['text']}: {'/'.join(c['before'])} → {'/'.join(c['after'])}")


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
    a = actions.add_parser("verify", help="verify the ledger, GABC, printable score and practice audio")
    a.add_argument("edition",type=Path)
    a.add_argument("--parent",type=Path, help="replay the last revision from this verified edition")
    a = actions.add_parser("revise", help="pin a half-verse's cadence accents and export a new editable edition")
    a.add_argument("edition",type=Path)
    a.add_argument("--half", choices=HALVES, required=True)
    a.add_argument("--accents", type=int, nargs="+", required=True, metavar="SYLLABLE")
    a.add_argument("--reason", required=True)
    a.add_argument("--out", required=True)
    a = actions.add_parser("drill", help="rehearse one half at a chosen speed and pitch, with optional echo time")
    a.add_argument("edition",type=Path)
    a.add_argument("--half",choices=HALVES,required=True)
    a.add_argument("--repeat",type=int,default=2)
    a.add_argument("--transpose",type=int,default=0,metavar="SEMITONES")
    a.add_argument("--speed",type=int,default=100,metavar="PERCENT")
    a.add_argument("--echo",action="store_true",help="leave one full phrase for an unaccompanied response")
    a.add_argument("--out",required=True)
    args = p.parse_args()
    try:
        if args.action == "verify":
            verify(args.edition,args.parent)
            return
        if args.action == "drill":
            _, _, rows, _ = edition_data(args.edition)
            publish_drill(args,rows)
            return
        if args.action == "revise":
            revise(args)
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
