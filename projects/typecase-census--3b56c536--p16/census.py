"""Typecase Census: exact, bounded selection over preferred Unicode scalar mappings."""
import hashlib
import io
import itertools
import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from fontTools.ttLib import TTFont


PREFERENCES = ((3, 10), (0, 6), (0, 4), (3, 1), (0, 3), (0, 2), (0, 1), (0, 0))
SCHEMA = "typecase-census/v1"
RANKED_SCHEMA = "typecase-census/v2"
MAX_FONTS, MAX_SCALARS, MAX_NODES, ORACLE_LIMIT = 64, 8192, 1000000, 12
MAX_FONT_BYTES, MAX_INPUT_BYTES = 64 << 20, 4 << 20
NORMALIZATIONS = ("literal", "NFC", "NFD", "NFKC", "NFKD")


def label(cp):
    return f"U+{cp:04X}"


def valid_scalar(cp):
    return 0 <= cp <= 0x10FFFF and not 0xD800 <= cp <= 0xDFFF


def bounded_bytes(path, limit):
    with Path(path).open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path}: input exceeds {limit} bytes")
    return data


def parse_points(text):
    values = set()
    for line in text.splitlines():
        for item in line.split("#", 1)[0].replace(",", " ").split():
            match = re.fullmatch(r"U\+([\da-f]{1,6})(?:\.\.U\+([\da-f]{1,6}))?", item, re.I | re.ASCII)
            if not match:
                raise ValueError(f"invalid repertoire token {item!r}")
            start = int(match[1], 16)
            end = int(match[2] or match[1], 16)
            if start > end or end > 0x10FFFF or (start <= 0xDFFF and end >= 0xD800):
                raise ValueError(f"invalid Unicode scalar range {item!r}")
            if end - start + 1 > MAX_SCALARS:
                raise ValueError("range exceeds repertoire limit")
            values.update(range(start, end + 1))
            if len(values) > MAX_SCALARS:
                raise ValueError("repertoire exceeds scalar limit")
    return sorted(values)


def get_request(args, normal):
    if normal not in NORMALIZATIONS:
        raise ValueError("invalid normalization")
    if args.repertoire is not None:
        if normal != "literal":
            raise ValueError("normalization applies only to a text input")
        return parse_points(bounded_bytes(args.repertoire, MAX_INPUT_BYTES).decode("utf-8"))
    text = args.text
    if args.text_file is not None:
        text = bounded_bytes(args.text_file, MAX_INPUT_BYTES).decode("utf-8")
    if text is None:
        return None
    if normal != "literal":
        text = unicodedata.normalize(normal, text)
    points = sorted(set(map(ord, text)))
    if len(points) > MAX_SCALARS or not all(map(valid_scalar, points)):
        raise ValueError("input exceeds scalar limit or contains a surrogate")
    return points


@dataclass
class Face:
    id: str
    digest: str
    table: dict | None
    gids: dict


def parse_paths(values):
    if not 1 <= len(values) <= MAX_FONTS:
        raise ValueError(f"supply 1 through {MAX_FONTS} candidate faces")
    paths = {}
    for value in values:
        face, sep, path = value.partition("=")
        if not sep or not path or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", face):
            raise ValueError("expected ID=PATH with a 1–64 character ASCII face ID")
        if face in paths:
            raise ValueError(f"duplicate candidate ID {face}")
        paths[face] = Path(path)
    return dict(sorted(paths.items()))


def read_face(face, path, points):
    data = bounded_bytes(path, MAX_FONT_BYTES)
    if data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise ValueError(f"{face}: expected a single uncompressed TTF/OTF sfnt")
    table = None
    gids = {}
    try:
        with TTFont(io.BytesIO(data), lazy=True) as font:
            if "cmap" in font:
                for platform, encoding in PREFERENCES:
                    sub = font["cmap"].getcmap(platform, encoding)
                    if sub is None:
                        continue
                    if sub.format not in (0, 2, 4, 6, 12, 13):
                        raise ValueError(f"unsupported preferred cmap format {sub.format}")
                    table = {"platform": platform, "encoding": encoding, "format": sub.format}
                    size = font["maxp"].numGlyphs
                    for cp in points:
                        name = sub.cmap.get(cp)
                        if name is not None:
                            gid = font.getGlyphID(name)
                            if gid >= size:
                                raise ValueError(f"invalid glyph ID {gid}")
                            if gid > 0:
                                gids[cp] = gid
                    break
    except Exception as exc:
        raise ValueError(f"{face}: font parsing failed ({exc})") from exc
    return Face(face, hashlib.sha256(data).hexdigest(), table, gids)


def greedy(masks, target):
    remaining = target
    selected = []
    while remaining:
        best = max(range(len(masks)), key=lambda i: (masks[i] & remaining).bit_count())
        selected.append(best)
        remaining &= ~masks[best]
    # Drop redundant faces so even an interrupted result has private witnesses.
    for i in reversed(selected.copy()):
        others = 0
        for j in selected:
            if j != i:
                others |= masks[j]
        if others == target:
            selected.remove(i)
    return sorted(selected)


def minimum_cover(masks, budget):
    """Input masks are ordered by face ID. Search by size, then increasing index."""
    if type(budget) is not int or not 0 <= budget <= MAX_NODES:
        raise ValueError(f"node budget must be 0 through {MAX_NODES}")
    n = len(masks)
    suffix = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suffix[i] = suffix[i + 1] | masks[i]
    target = suffix[0]
    incumbent = greedy(masks, target)
    nodes = 0

    def result(status, selected, lower):
        return selected, {"status": status, "lower_bound": lower, "upper_bound": len(selected),
                          "node_budget": budget, "nodes_visited": nodes,
                          "tie_resolved": status == "optimal"}

    if not target:
        return result("optimal", [], 0)

    class Interrupted(Exception):
        pass

    def search(start, remaining, slots, prefix):
        nonlocal nodes
        if nodes >= budget:
            raise Interrupted
        nodes += 1
        if not remaining:
            return prefix
        if not slots or n - start < slots or remaining & ~suffix[start]:
            return None
        max_gain = max((remaining & m).bit_count() for m in masks[start:])
        if max_gain * slots < remaining.bit_count():
            return None
        for i in range(start, n - slots + 1):
            if remaining & masks[i]:
                found = search(i + 1, remaining & ~masks[i], slots - 1, prefix + [i])
                if found is not None:
                    return found
        return None

    first = math.ceil(target.bit_count() / max(m.bit_count() for m in masks))
    for size in range(first, len(incumbent) + 1):
        try:
            choice = search(0, target, size, [])
        except Interrupted:
            return result("incomplete", incumbent, size)
        if choice is not None:
            return result("optimal", choice, len(choice))
    raise RuntimeError("feasible incumbent missing from exact search")


def exhaustive(faces, target):
    """Independent set-based combination oracle; no masks or search pruning."""
    for size in range(len(faces) + 1):
        for subset in itertools.combinations(faces, size):
            union = set().union(*(set(f.gids) for f in subset))
            if union == target:
                return [f.id for f in subset]
    raise RuntimeError("no cover of reachable union")


def load_faces(paths, points):
    return [read_face(name, path, points) for name, path in paths.items()]


def make_report(faces, points, normal, budget, ranked_order=None):
    positions = {cp: i for i, cp in enumerate(points)}
    masks = [sum(1 << positions[cp] for cp in f.gids) for f in faces]
    indexes, optimization = minimum_cover(masks, budget)
    selected = [faces[i] for i in indexes]
    covered = set().union(*(set(f.gids) for f in selected))
    attributions = []
    assigned = set()
    for f in selected:
        mine = set(f.gids) - assigned
        assigned.update(mine)
        exclusive = set(f.gids).difference(*(g.gids for g in selected if g.id != f.id))
        cp = min(exclusive)
        attributions.append({"id": f.id, "assigned": [label(c) for c in sorted(mine)],
                             "private_scalar": label(cp),
                             "membership_gids": {g.id: g.gids.get(cp, 0) for g in selected}})
    report = {"schema": SCHEMA, "normalization": normal, "requested": [label(c) for c in points],
            "candidates": [{"id": f.id, "sha256": f.digest, "preferred_cmap": f.table,
                            "requested_hits": len(f.gids)} for f in faces],
            "optimization": optimization, "selected": [f.id for f in selected],
            "unresolved": [label(c) for c in sorted(set(points) - covered)],
            "witnesses": attributions}
    if ranked_order is not None:
        report["schema"] = RANKED_SCHEMA
        report["ranked_comparison"] = ranked_comparison(ranked_order, faces, report["selected"], optimization)
    return report


def ranked_comparison(order, faces, selected, optimization):
    """Trim zero incremental coverage, then retain original priority in both bundles."""
    by_id = {f.id: f for f in faces}
    if (not isinstance(order, list) or not all(isinstance(x, str) for x in order)
            or sorted(order) != sorted(by_id)):
        raise ValueError("ranked order must contain every candidate ID exactly once")
    first = {}
    chosen_first = {}
    rows = []
    retained = []
    for name in order:
        hits = by_id[name].gids
        added = sorted(set(hits).difference(first))
        if added:
            retained.append(name)
        for cp in added:
            first[cp] = name
        if name in selected:
            for cp in hits:
                chosen_first.setdefault(cp, name)
        rows.append({"id": name, "new_scalars": list(map(label, added)),
                     "already_covered_count": len(hits) - len(added), "cumulative_count": len(first)})

    changes = {}
    for cp in sorted(first):
        before, after = first[cp], chosen_first[cp]
        if before != after:
            changes.setdefault((before, after), []).append(label(cp))
    ranked_size = len(retained)
    return {"order": order, "faces": rows, "retained": retained, "count": ranked_size,
            "count_delta_vs_incumbent": ranked_size - len(selected),
            "excess_over_minimum_bounds": [
                max(0, ranked_size - optimization["upper_bound"]), ranked_size - optimization["lower_bound"]],
            "first_provider_changes": [
                {"ranked": before, "selected": after, "scalars": changes[before, after]}
                for before, after in sorted(changes)]}
