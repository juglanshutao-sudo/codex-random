#!/usr/bin/env python3
"""Inspect horizontal scan lines of upright EAN-13 print proofs."""
import argparse
from collections import Counter
import hashlib
import io
import itertools
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from PIL import Image

L = "0001101 0011001 0010011 0111101 0100011 0110001 0101111 0111011 0110111 0001011".split()
R = [bits.translate(str.maketrans("01", "10")) for bits in L]
G = [bits[::-1] for bits in R]
PARITIES = "LLLLLL LLGLGG LLGGLG LLGGGL LGLLGG LGGLLG LGGGLL LGLGLG LGLGGL LGGLGL".split()
LEFT = {bits: (str(i), name) for name, alphabet in (("L", L), ("G", G)) for i, bits in enumerate(alphabet)}
RIGHT = {bits: (str(i), "R") for i, bits in enumerate(R)}
GUARDS = [(0, "101"), (45, "01010"), (92, "101")]


def threshold(row):
    counts = Counter(row)
    levels = sorted(counts)
    # Otsu, midpoint of the best pair of adjacent occupied grey levels.
    total = len(row)
    gray_sum = sum(k*v for k, v in counts.items())
    best = -1
    weight = weighted_sum = 0
    split = levels[0]
    for level, following in zip(levels, levels[1:]):
        weight += counts[level]
        weighted_sum += level * counts[level]
        between = (weighted_sum*total - gray_sum*weight)**2 / (weight*(total-weight))
        if between > best:
            best, split = between, (level+following)//2
    return split


def interpret(bits):
    groups, digits, parity = [], [], []
    bad_modules = []
    for first, want in GUARDS:
        seen = bits[first:first+len(want)]
        groups.append(dict(kind="guard", first=first, bits=seen, expected=want, ok=seen == want))
        bad_modules.extend(first+i for i, (a,b) in enumerate(zip(want,seen)) if a != b)
    for j in range(12):
        first = 3+7*j if j < 6 else 50+7*(j-6)
        seen = bits[first:first+7]
        digit, cls = (LEFT if j < 6 else RIGHT).get(seen, ("?", "?"))
        groups.append(dict(kind="digit", first=first, bits=seen, digit=digit, alphabet=cls, ok=digit != "?"))
        digits.append(digit)
        if j < 6:
            parity.append(cls)
    pattern = "".join(parity)
    lead = str(PARITIES.index(pattern)) if pattern in PARITIES else "?"
    number = lead+"".join(digits)
    expected = None
    if "?" not in number[:12]:
        expected = str(-sum(int(c)*(1 if i%2 == 0 else 3) for i,c in enumerate(number[:12])) % 10)
    issues = []
    if bad_modules:
        issues.append("guard")
    if "?" in digits:
        issues.append("digit_pattern")
    if lead == "?":
        issues.append("left_parity")
    if expected is not None and number[-1] != "?" and expected != number[-1]:
        issues.append("checksum")
    return dict(bits=bits, groups=sorted(groups,key=lambda x:x["first"]), parity=pattern,
                candidate=number, expected_check=expected, guard_errors=bad_modules, issues=issues)


def candidate_windows(dark):
    lengths = [(value,len(list(group))) for value,group in itertools.groupby(dark)]
    ends = list(itertools.accumulate(n for _, n in lengths))
    for i,(value,_) in enumerate(lengths):
        if not value:
            continue
        start = ends[i-1] if i else 0
        # EAN-13 has 59 runs. Allow up to two splits/joins on a scuffed scan.
        for count in (59,57,61,55,63):
            j = i+count-1
            if j >= len(lengths):
                continue
            stop = ends[j]
            pitch = (stop-start)/95
            if (stop-start+1)/95 < 1.5:
                continue
            guards = [lengths[k][1] for k in (i,i+1,i+2,j-2,j-1,j)]
            if any(abs(n-pitch) > max(1, pitch*0.49) for n in guards):
                continue
            yield start, stop, ends[i:j], lengths[i-1][1] if i else 0, lengths[j+1][1] if j+1<len(lengths) else 0


def fit_low_resolution(start, stop, inner_edges, dark):
    """Invert pixel-center quantization of all edges on a straight 95X grid."""
    edges = [start, *inner_edges, stop]
    assignments = set()
    results = {}
    # Each end of the symbol is independently quantized within half a pixel.
    # Nearby seeds recover the integer index of each transition. The following
    # interval intersection then solves continuously, independent of seed spacing.
    for left_shift in (-0.5, -0.25, 0, 0.25, 0.5):
        for right_shift in (-0.5, -0.25, 0, 0.25, 0.5):
            origin = start+left_shift
            pitch = (stop+right_shift-origin)/95
            assignments.add(tuple(round((e-origin)/pitch) for e in edges))
    for indices in sorted(assignments):
        if any(b <= a for a,b in zip(indices,indices[1:])):
            continue
        low, high = 1.5, (stop-start+1)/95
        for j,(edge,index) in enumerate(zip(edges,indices)):
            for i in range(j):
                span, count = edge-edges[i], index-indices[i]
                low = max(low, (span-1)/count)
                high = min(high, (span+1)/count)
            if low > high+1e-9:
                break
        if low > high+1e-9:
            continue
        pitch = (low+high)/2
        origin_lo = max(e-0.5-k*pitch for e,k in zip(edges,indices))
        origin_hi = min(e+0.5-k*pitch for e,k in zip(edges,indices))
        origin = (origin_lo+origin_hi)/2
        centers = [int(origin+(k+0.5)*pitch) for k in range(95)]
        bits = "".join(str(dark[x]) for x in centers)
        results[bits] = (centers, dict(origin_x=round(origin,6), pitch_px=round(pitch,6),
                                      pitch_range=[round(low,6),round(high,6)]))
    return results


def inspect_interior(dark, start, stop, bits):
    """Compare reliable pixel centers against the decoded lattice."""
    unit = (stop-start)/95
    if unit < 4:
        return dict(status="undersampled", min_pitch_px=4)
    # Exclude a one-pixel-radius band at actual expected ink/space transitions.
    # Consecutive same-colour modules have no physical edge between them.
    transitions = [start+i*unit for i in range(1,95) if bits[i] != bits[i-1]]
    transitions = [start,*transitions,stop]
    tested = [0]*95
    anomalies = []
    edge = 1
    for x in range(start,stop):
        center = x+0.5
        while center > transitions[edge]:
            edge += 1
        if min(center-transitions[edge-1],transitions[edge]-center) <= 1:
            continue
        module = min(94, int((center-start)/unit))
        tested[module] += 1
        if dark[x] == int(bits[module]):
            continue
        kind = "extra_ink" if dark[x] else "missing_ink"
        if anomalies and anomalies[-1]["span"][1]==x and anomalies[-1]["kind"]==kind:
            anomalies[-1]["span"][1] = x+1
            anomalies[-1]["module_range"][1] = module+1
        else:
            anomalies.append(dict(kind=kind, span=[x,x+1], module_range=[module,module+1]))
    return dict(status="inspected", edge_exclusion_px=1, tested_by_module=tested,
                tested_px=sum(tested), mismatch_px=sum(a["span"][1]-a["span"][0] for a in anomalies),
                anomalies=anomalies)


def scan(row, y):
    cut = threshold(row)
    dark = bytes(pixel <= cut for pixel in row)
    result = dict(y=y, threshold=cut, contrast=max(row)-min(row), issues=[])
    if result["contrast"] < 24:
        return dict(result, issues=["low_contrast"])
    best = None
    valid = []
    uncertain = False
    for start,stop,edges,left,right in candidate_windows(dark):
        unit = (stop-start)/95
        fit = None
        if unit < 2:
            models = fit_low_resolution(start,stop,edges,dark)
            if len(models) != 1:
                uncertain = True
                continue
            bits, (centers, fit) = next(iter(models.items()))
        else:
            centers = [int(start+(i+0.5)*unit) for i in range(95)]
            bits = "".join(str(dark[k]) for k in centers)
        parsed = interpret(bits)
        quality = sum(g["ok"] for g in parsed["groups"])
        if quality < 11:
            continue
        score = (not parsed["issues"],quality,parsed["parity"] in PARITIES,-len(parsed["guard_errors"]))
        item = (score,start,stop,left,right,centers,parsed,fit)
        if not parsed["issues"]:
            valid.append((start,stop,parsed["candidate"]))
        if best is None or score > best[0]:
            best = item
    if best is None:
        return dict(result, issues=["resolution_uncertain" if uncertain else "no_grid"])
    if len(valid)>1:
        return dict(result, issues=["multiple_symbols"], symbols=valid)
    _,start,stop,left,right,centers,parsed,fit = best
    unit = (stop-start)/95
    zones = {}
    result.update(parsed)
    if fit:
        result["grid_fit"] = fit
    result["decoded"] = None if parsed["issues"] else parsed["candidate"]
    if result["decoded"]:
        result["interior"] = inspect_interior(dark,start,stop,result["bits"])
        if result["interior"].get("anomalies"):
            result["issues"].append("interior_defect")
    for side,px,required,edge in (("left",left,11,start-left==0), ("right",right,7,stop+right==len(row))):
        zones[side] = dict(pixels=px, modules=round(px/unit,3), required=required,
                           deficit_px=max(0, math.ceil(required*(stop-start)/95)-px),
                           limit="image_edge" if edge else "ink")
        if zones[side]["deficit_px"]:
            result["issues"].append("quiet_"+side)
    return dict(result, span=[start,stop], module_px=round(unit,5), quiet=zones,
                center_x=centers, center_gray=[row[x] for x in centers])


def inspect(path, rows=None):
    if path.stat().st_size > 64*1024*1024:
        raise ValueError("PNG exceeds the 64 MiB input limit")
    data = path.read_bytes()
    with Image.open(io.BytesIO(data)) as source:
        if source.format != "PNG":
            raise ValueError("input must be a PNG")
        if source.width*source.height > 32_000_000 or source.width > 16000:
            raise ValueError("PNG exceeds 32 megapixels or 16000 px width")
        if getattr(source,"n_frames",1) != 1:
            raise ValueError("use a single-frame PNG")
        rgba = source.convert("RGBA")
        gray = Image.new("RGB", source.size, "white")
        gray.paste(rgba, mask=rgba.getchannel("A"))
        gray = gray.convert("L")
    if rows is None:
        rows = sorted({int((gray.height-1)*f) for f in (.25,.375,.5,.625,.75)})
    if not rows or len(rows)>64 or len(set(rows)) != len(rows) or any(y<0 or y>=gray.height for y in rows):
        raise ValueError(f"choose 1–64 distinct rows in 0..{gray.height-1}")
    readings = [scan(gray.crop((0,y,gray.width,y+1)).tobytes(), y) for y in rows]
    counts = Counter(r["decoded"] for r in readings if r.get("decoded"))
    values = list(counts)
    status = "conflict" if len(values)>1 else "unreadable" if not values else "review" if any(r["issues"] for r in readings) else "pass"
    if len(values)==1:
        source = next(r for r in readings if r.get("decoded"))
        for r in readings:
            if "bits" in r:
                r["different_modules"] = [i for i,(a,b) in enumerate(zip(source["bits"],r["bits"])) if a!=b]
    return dict(schema=1, file=path.name, sha256=hashlib.sha256(data).hexdigest(),
                size=list(gray.size), status=status, decoded_counts=dict(counts), rows=readings)


def summary(report):
    print(f"{report['status'].upper()}  {report['file']}  {report['size'][0]} × {report['size'][1]} px")
    for row in report["rows"]:
        prefix = f"y={row['y']:>4}  "
        if "span" not in row:
            print(prefix+", ".join(row["issues"]))
            continue
        a,b = row["span"]
        q = row["quiet"]
        message = (f"{row['candidate']}  x=[{a},{b})  X={row['module_px']:.3f}px  "
                   f"L={q['left']['modules']:.2f}X  R={q['right']['modules']:.2f}X")
        if row["issues"]:
            message += "  "+", ".join(row["issues"])
        for side in ("left","right"):
            if q[side]["deficit_px"]:
                message += f"  {side} needs {q[side]['deficit_px']}px"
        if row.get("different_modules"):
            message += f"  differing modules={row['different_modules']}"
        for defect in row.get("interior",{}).get("anomalies",[]):
            a,b = defect["span"]
            message += f"  {defect['kind']} x=[{a},{b})"
        print(prefix+message)


def save(report, target):
    text = json.dumps(report,ensure_ascii=False,separators=(",",":"))+"\n"
    # Write then replace, so a failed export cannot truncate a previous report.
    with tempfile.NamedTemporaryFile(mode="w", dir=target.parent, encoding="utf-8", delete=False) as f:
        temporary = Path(f.name)
        try:
            f.write(text)
            f.close()
            os.replace(temporary,target)
        finally:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image",type=Path)
    parser.add_argument("--rows",help="comma-separated zero-based y coordinates, e.g. 40,60,80")
    parser.add_argument("--json",type=Path,metavar="FILE",help="atomic detailed report export")
    args=parser.parse_args()
    try:
        rows = None if args.rows is None else [int(s) for s in args.rows.split(",")]
        if args.json and args.json.resolve()==args.image.resolve():
            raise ValueError("report target is the source image")
        report=inspect(args.image,rows)
        if args.json:
            save(report,args.json)
        summary(report)
    except (OSError, ValueError, Image.DecompressionBombError) as e:
        print(f"stripecheck: {e}", file=sys.stderr)
        return 2
    return 0 if report["status"]=="pass" else 1


if __name__ == "__main__":
    sys.exit(main())
