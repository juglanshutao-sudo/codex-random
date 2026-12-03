"""Preserve editorial decisions when repointing one half of an existing edition."""
from copy import deepcopy

from underlay import HALVES, require, solve, verse_data


def anchors(rows, half):
    return [r["i"] for r in rows[half] if r["role"] == "accent"]


def revise_state(old, choices, old_rows, half, requested, reason):
    data, lines, _, tone, fits = old
    require(isinstance(reason,str) and reason.strip() == reason and 1 <= len(reason) <= 200 and reason.isprintable(),
            "revision reason: use 1–200 printable characters")
    count = len(tone[half]["accents"])
    require(len(requested)==count and requested==sorted(set(requested)),
            f"{half}: give exactly {count} distinct accent position(s) in reading order")
    for i in requested:
        require(type(i) is int and 1<=i<=len(lines[half]),f"{half}: position {i} outside this half")
        require(lines[half][i-1].stress, f"{half} #{i} {lines[half][i-1].text}: mark word stress in the source first")
    out = deepcopy(data)
    out["locks"] = [l for l in out["locks"] if not (l["half"]==half and l["role"]=="accent")]
    for h in HALVES:
        if h!=half and len(fits[h])==1:
            continue
        positions = requested if h==half else anchors(old_rows,h)
        why = reason if h==half else f"Retain parent edition choice {choices[HALVES.index(h)]}."
        for i in positions:
            existing = next((l for l in out["locks"] if l["half"]==h and l["syllable"]==i),None)
            if existing:
                require(existing["role"]=="accent",f"{h} #{i}: existing {existing['role']} lock — {existing['reason']}")
            else:
                out["locks"].append({"half":h,"syllable":i,"role":"accent","reason":why})
    new_lines,new_locks = verse_data(out)
    new_fits = {h:solve(new_lines[h],new_locks[h],tone,h) for h in HALVES}
    return out,new_lines,new_locks,tone,new_fits


def revision_record(parent_sha, old_rows, new_rows, half, reason):
    changes = []
    for old,new in zip(old_rows[half],new_rows[half]):
        before = [old["role"],old["notes"]]
        after = [new["role"],new["notes"]]
        if before!=after:
            changes.append({"syllable":old["i"],"text":old["text"],"before":before,"after":after})
    return {"parent_ledger_sha256":parent_sha,"half":half,"previous":anchors(old_rows,half),
            "selected":anchors(new_rows,half),"reason":reason,"changes":changes}
