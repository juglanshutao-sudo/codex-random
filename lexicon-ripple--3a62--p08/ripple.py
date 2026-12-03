"""Trace CLDF mapping changes into individual forms and external matrix membership."""
import argparse
import csv
import json
import os
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from wordlist import AXES, AuditError, Snapshot


def state(ids):
    if ids is None:
        return "absent"
    return "unmapped" if not ids else "mapped" if len(ids) == 1 else "ambiguous"


def transition(old, new):
    if old is None:
        return "entity_added"
    if new is None:
        return "entity_removed"
    if "ambiguous" in (state(old), state(new)):
        return "ambiguity_changed"
    if not old:
        return "mapping_gained"
    if not new:
        return "mapping_lost"
    return "remapped"


def mapping_evidence(snap, axis, ident):
    values = snap.maps[axis].get(ident)
    if values is None:
        return None
    table = snap.tables[AXES[axis][0]]
    return dict(state=state(values), ids=list(values), resource=table.url, line=table.rows[ident].line)


def inspect_form(snap, ident):
    refs = snap.forms.get(ident)
    if refs is None:
        return None
    axes = {}
    why = []
    cell = []
    for axis, local in refs.items():
        parents = {key: list(snap.maps[axis][key]) for key in local}
        axes[axis] = parents
        if len(local) != 1:
            why.append(axis + (".multiple_references" if local else ".missing_reference"))
            continue
        ids = parents[local[0]]
        if len(ids) != 1:
            why.append(axis + "." + state(ids))
        else:
            cell.append(ids[0])
    return dict(references=axes, unresolved=why, cell=cell if not why else None)


def disposition(old, new):
    """Classify one changed form independently of the number of changed parents."""
    if old is None:
        return "form_added"
    if new is None:
        return "form_removed"
    previous, current = old["cell"], new["cell"]
    if previous is None:
        return "unresolved_both" if current is None else "became_resolved"
    if current is None:
        return "became_unresolved"
    return "same_external_cell" if previous == current else "moved_external_cell"


def collect_member(grid, ident, evidence):
    if evidence and evidence["cell"]:
        local_pair = tuple(next(iter(evidence["references"][axis])) for axis in AXES)
        grid[tuple(evidence["cell"])][ident] = local_pair


def local_groups(members):
    return [dict(language_id=pair[0], parameter_id=pair[1], forms=count)
            for pair, count in sorted(Counter(members.values()).items())]


def source(snap, ident, evidence):
    if evidence is None:
        return None
    t = snap.tables["FormTable"]
    row = t.rows[ident]
    parents, foreign_keys = {}, {}
    for axis, ids in evidence["references"].items():
        target_name, _, mapping = AXES[axis]
        target = snap.tables[target_name]
        link = snap.links[axis]
        foreign_keys[axis] = {c: row.cells[c] for c in link.source}
        parents[axis] = []
        for key in ids:
            parent = target.rows[key]
            parents[axis].append(dict(id=key, **mapping_evidence(snap, axis, key),
                                      join_key={c: parent.cells[c] for c in link.destination},
                                      mapping_column=target.properties.get(mapping)))
    return dict(**evidence, resource=t.url, line=row.line, form=row.cells[t.column("form")],
                foreign_keys=foreign_keys, parent_rows=parents)


def compare(before, after):
    mappings, impacts, review, cells = [], [], [], []
    for axis in AXES:
        a, b = before.maps[axis], after.maps[axis]
        for ident in sorted(a.keys() | b.keys()):
            x, y = a.get(ident), b.get(ident)
            old, new = [mapping_evidence(s, axis, ident) for s in (before, after)]
            if x != y:
                mappings.append(dict(axis=axis, id=ident, change=transition(x, y), before=old, after=new))
            if any(d and d["state"] != "mapped" for d in (old, new)):
                review.append(dict(kind="mapping", axis=axis, id=ident, before=old, after=new))
    old_cells, new_cells = defaultdict(dict), defaultdict(dict)
    for ident in sorted(before.forms.keys() | after.forms.keys()):
        x, y = inspect_form(before, ident), inspect_form(after, ident)
        collect_member(old_cells, ident, x)
        collect_member(new_cells, ident, y)
        if any(e and e["unresolved"] for e in (x, y)):
            review.append(dict(kind="form", id=ident, before=source(before, ident, x), after=source(after, ident, y)))
        if x == y:
            continue
        if x is None or y is None:
            causes = ["form_added" if x is None else "form_removed"]
        else:
            causes = []
            for axis in AXES:
                left, right = x["references"][axis], y["references"][axis]
                if left.keys() != right.keys():
                    causes.append(axis + ".references_changed")
                if any(left[k] != right[k] for k in left.keys() & right.keys()):
                    causes.append(axis + ".mapping_changed")
        impacts.append(dict(id=ident, disposition=disposition(x, y), causes=causes,
                            before=source(before, ident, x), after=source(after, ident, y)))
    merged = []
    for key in sorted(old_cells.keys() | new_cells.keys()):
        previous, following = old_cells[key], new_cells[key]
        if len(set(previous.values())) > 1 or len(set(following.values())) > 1:
            merged.append(dict(glottocode=key[0], concepticon_id=key[1],
                               before=local_groups(previous), after=local_groups(following)))
        if previous.keys() != following.keys():
            cells.append(dict(glottocode=key[0], concepticon_id=key[1],
                              before_count=len(previous), after_count=len(following),
                              removed=sorted(previous.keys() - following.keys()), added=sorted(following.keys() - previous.keys())))
    return dict(format="lexicon-ripple/1", before=before.provenance, after=after.provenance,
                summary=dict(mapping_changes=len(mappings), affected_form_ids=len(impacts),
                             changed_cells=len(cells), review_items=len(review)),
                mappings=mappings, forms=impacts, cells=cells, review=review, merged_cells=merged)


def save_report(path, report, snapshots):
    target = path.resolve()
    for snap in snapshots:
        if target in snap.input_paths or (
                target.exists() and any(p.exists() and target.samefile(p) for p in snap.input_paths)):
            raise AuditError(f"output would overwrite input: {target}")
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf8", delete=False) as f:
        stage = f.name
        try:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.replace(stage, path)
        finally:
            Path(stage).unlink(missing_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path, help="earlier Wordlist metadata JSON")
    p.add_argument("after", type=Path, help="later Wordlist metadata JSON")
    p.add_argument("-o", "--output", type=Path, help="save detailed JSON here (default stdout)")
    args = p.parse_args(argv)
    try:
        a, b = Snapshot(args.before), Snapshot(args.after)
        report = compare(a, b)
        if args.output:
            save_report(args.output, report, (a, b))
            print(json.dumps(report["summary"]))
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2))
    except (AuditError, OSError, ValueError, TypeError, AttributeError, LookupError, RuntimeError, csv.Error) as exc:
        print(f"ripple: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
