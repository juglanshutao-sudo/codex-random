"""Check witnesses and recount exhaustive bundles by a separate frontier recursion."""
from collections import Counter
from functools import lru_cache
import hashlib
from source_io import load_json
from engine import norm, parse, tile_id


def recount(puzzle):
    """Fill the lexicographically first unoccupied cell, with no MRV placement index."""
    ordered = sorted(puzzle.board)
    bits = {p: 1 << i for i, p in enumerate(ordered)}
    counts = tuple(k.count for k in puzzle.kinds)
    if sum(len(k.forms[0])*k.count for k in puzzle.kinds) != len(ordered):
        return 0
    starts = []
    for x,y in ordered:
        candidates = []
        for i,k in enumerate(puzzle.kinds):
            for form in k.forms:
                ax,ay = min(form)
                cells = [(x+dx-ax, y+dy-ay) for dx,dy in form]
                if all(p in bits for p in cells):
                    candidates.append((i,sum(bits[p] for p in cells)))
        starts.append(candidates)

    @lru_cache(maxsize=120_000)
    def count(free, remaining):
        if not free:
            return int(not any(remaining))
        answer = 0
        anchor = (free & -free).bit_length()-1
        for i,cover in starts[anchor]:
            if not remaining[i] or free & cover != cover:
                continue
            other = list(remaining)
            other[i] -= 1
            answer += count(free ^ cover,tuple(other))
        return answer

    result = count((1 << len(ordered))-1, counts)
    count.cache_clear()
    return result


def board_maps(puzzle):
    """Distinct permutations induced by permitted rigid motions that preserve the mask."""
    ordered = sorted(puzzle.board)
    bx = min(x for x,_ in ordered)
    by = min(y for _,y in ordered)
    permutations = set()
    maps = []
    for sign in ((1,-1) if puzzle.reflect else (1,)):
        transformed = [(sign*x,y) for x,y in ordered]
        for _ in range(4):
            dx = bx-min(x for x,_ in transformed)
            dy = by-min(y for _,y in transformed)
            dest = tuple((x+dx,y+dy) for x,y in transformed)
            if set(dest) == puzzle.board and dest not in permutations:
                maps.append(dict(zip(ordered,dest)))
                permutations.add(dest)
            transformed = [(-y,x) for x,y in transformed]
    return maps


def read_witness(raw, puzzle):
    if not isinstance(raw,list):
        raise ValueError("witness must be an array")
    used = set()
    counts = Counter()
    parts = []
    kinds = {tile_id(i):k for i,k in enumerate(puzzle.kinds)}
    for piece in raw:
        if not isinstance(piece,dict) or set(piece) != {"tile","cells"}:
            raise ValueError("invalid witness piece")
        name,points = piece["tile"],piece["cells"]
        if not isinstance(name,str) or name not in kinds or not isinstance(points,list):
            raise ValueError("unknown witness tile or invalid cells")
        if len(points) != len(kinds[name].forms[0]) or not all(
            isinstance(p,list) and len(p)==2 and all(type(v) is int for v in p) for p in points
        ):
            raise ValueError("invalid witness coordinate list")
        coords = tuple(sorted(tuple(p) for p in points))
        group = set(coords)
        if len(group) != len(coords) or used & group or not group <= puzzle.board:
            raise ValueError("witness cells repeated, overlapping, or outside the board")
        if norm(coords) not in kinds[name].forms:
            raise ValueError("witness tile shape or handedness differs from inventory")
        used.update(group)
        counts[name] += 1
        parts.append((name,coords))
    if used != puzzle.board or counts != {i:k.count for i,k in kinds.items()}:
        raise ValueError("witness leaves cells or inventory uncovered")
    return tuple(sorted(parts))


def orbit_key(tiling, maps):
    return min(tuple(sorted((name,tuple(sorted(mapping[p] for p in coords))) for name,coords in tiling))
               for mapping in maps)


def audit_bundle(path):
    source = (path/"source.json").read_bytes()
    puzzle = parse(load_json(source))
    cert = load_json((path/"certificate.json").read_text(encoding="utf-8"))
    if not isinstance(cert,dict) or cert.get("schema")!="orbitcover-certificate/1":
        raise ValueError("unrecognized certificate schema")
    if hashlib.sha256(source).hexdigest() != cert.get("source_sha256"):
        raise ValueError("saved source digest differs from certificate")
    claimed,exhaustive = cert.get("solution_count"),cert.get("exhaustive")
    if type(claimed) is not int or claimed<0 or type(exhaustive) is not bool:
        raise ValueError("invalid certificate count or exhaustion flag")
    area = sum(len(k.forms[0])*k.count for k in puzzle.kinds)
    inventory = [{"tile":tile_id(i), "aliases":k.aliases, "count":k.count, "orientations":len(k.forms)}
                 for i,k in enumerate(puzzle.kinds)]
    if cert.get("inventory")!=inventory or cert.get("board_cells")!=len(puzzle.board) or cert.get("inventory_area")!=area:
        raise ValueError("certificate inventory or area differs from saved source")
    reason = cert.get("stop_reason")
    if exhaustive:
        if reason != ("area_mismatch" if area != len(puzzle.board) else "search_exhausted"):
            raise ValueError("certificate stop reason conflicts with source or exhaustion")
    elif reason not in ("node_limit","solution_limit","timeout"):
        raise ValueError("incomplete search requires a resource stop reason")
    expected = "multiple" if claimed >= 2 else "inconclusive" if not exhaustive else "unique" if claimed else "impossible"
    if cert.get("verdict")!=expected:
        raise ValueError("certificate verdict conflicts with count and exhaustion")
    maps = board_maps(puzzle)
    seen = set()
    classes = Counter()
    with (path/"solutions.jsonl").open(encoding="utf-8") as rows:
        for i,line in enumerate(rows,1):
            try:
                tiling = read_witness(load_json(line),puzzle)
            except ValueError as exc:
                raise ValueError(f"witness {i}: {exc}") from exc
            if tiling in seen:
                raise ValueError(f"witness {i} duplicates an earlier fixed-board tiling")
            seen.add(tiling)
            classes[orbit_key(tiling,maps)] += 1
    if len(seen)!=claimed:
        raise ValueError(f"certificate claims {claimed} but {len(seen)} distinct witnesses are present")
    check = recount(puzzle) if exhaustive else None
    if check is not None and check!=claimed:
        raise ValueError(f"frontier recount found {check}; certificate claims {claimed}")
    return {"fixed_witnesses":len(seen), "recount":check, "board_symmetries":len(maps),
            "symmetry_classes_seen":len(classes), "class_sizes":dict(sorted(Counter(classes.values()).items())),
            "class_count_exact":exhaustive,
            "equivalence":"board-preserving quarter-turns"+(" and reflections" if puzzle.reflect else ""),
            "verdict_fixed_board":expected}
