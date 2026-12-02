"""Local, direction-sensitive template learning for ordered, single-stroke paths."""
from collections import defaultdict
import hashlib
import json
import math

POINTS = 32
MODEL_TYPE = "gesture-folio/1"
MIN_MARGIN = 0.12


def name(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise ValueError(f"{field} needs 1–200 characters")
    if value != value.strip() or not value.isprintable():
        raise ValueError(f"invalid whitespace/control character in {field}")
    return value


def path_points(raw):
    if not isinstance(raw, list) or not 2 <= len(raw) <= 50_000:
        raise ValueError("a stroke needs 2–50000 ordered [x,y] points")
    points = []
    for pair in raw:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("expected [x,y] for every point")
        if not all(type(v) in (int, float) and -1e12 <= v <= 1e12 for v in pair):
            raise ValueError("coordinates must be finite numbers within ±1e12")
        pair = (float(pair[0]), float(pair[1]))
        if not points or pair != points[-1]:
            points.append(pair)
    if len(points) < 2:
        raise ValueError("stationary stroke")
    return points


def normalize(raw):
    points = path_points(raw)
    xs, ys = zip(*points)
    scale = max(max(xs) - min(xs), max(ys) - min(ys))
    # Shift and scale before computing lengths, including for tiny coordinates.
    left, top = min(xs), min(ys)
    points = [((x-left)/scale, (y-top)/scale) for x,y in points]
    arc = [0.]
    for a, b in zip(points, points[1:]):
        arc.append(arc[-1] + math.dist(a,b))
    sampled = []
    j = 1
    for i in range(POINTS):
        at = arc[-1] * i / (POINTS - 1)
        while j < len(arc)-1 and arc[j] < at:
            j += 1
        width = arc[j] - arc[j-1]
        t = (at - arc[j-1])/width if width else 1.
        a,b = points[j-1], points[j]
        sampled.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
    cx, cy = (sum(v)/POINTS for v in zip(*sampled))
    return [(x-cx,y-cy) for x,y in sampled]


def distance(a,b):
    return math.sqrt(sum((x-u)**2 + (y-v)**2 for (x,y),(u,v) in zip(a,b)) / POINTS)


def representatives(indices, matrix):
    """Choose at most four real strokes per class, preserving minority styles."""
    if len(indices) <= 4:
        return indices
    def medoid(group):
        return min(group, key=lambda k: sum(matrix[k][j] for j in group))
    centers = [medoid(indices)]
    while len(centers) < 4:
        unused = [i for i in indices if i not in centers]
        centers.append(max(unused, key=lambda i: min(matrix[i][j] for j in centers)))
    clusters = defaultdict(list)
    for i in indices:
        nearest = min(centers, key=lambda k: matrix[i][k])
        clusters[nearest].append(i)
    return [medoid(group) for group in clusters.values()]


def train(samples):
    groups = defaultdict(list)
    for row in sorted(samples, key=lambda r: r["id"]):
        groups[row["label"]].append((row["id"], row["writer"], normalize(row["points"])))
    if len(groups) < 2:
        raise ValueError("training needs at least two labels")
    classes = {}
    for label, rows in sorted(groups.items()):
        if len(rows) < 2:
            raise ValueError(f"label {label!r} needs at least two examples")
        ix = list(range(len(rows)))
        matrix = [[0.] * len(rows) for _ in rows]
        for i in ix:
            for j in range(i):
                matrix[i][j] = matrix[j][i] = distance(rows[i][2],rows[j][2])
        writers = {r[1] for r in rows}
        by_writer = None not in writers and len(writers) > 1
        folds = defaultdict(list)
        for i in ix:
            folds[rows[i][1] if by_writer else i].append(i)
        calibration = []
        for excluded in folds.values():
            held = set(excluded)
            retained = representatives([j for j in ix if j not in held],matrix)
            calibration.extend(min(matrix[i][j] for j in retained) for i in excluded)
        quantile = sorted(calibration)[math.ceil(0.90 * len(calibration))-1]
        centers = representatives(ix,matrix)
        classes[label] = {
            "count": len(rows), "calibration": "leave-writer-out" if by_writer else "leave-example-out",
            "limit": min(0.33,max(0.045,quantile*1.15)),
            "templates": [{"source":rows[i][0],"path":rows[i][2]} for i in centers],
        }
    return {"format": MODEL_TYPE, "classes": classes, "min_margin": MIN_MARGIN}


def fingerprint(model):
    blob = json.dumps(model,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
    return hashlib.sha256(blob).hexdigest()


def recognize(model, raw):
    path = normalize(raw)
    ranking = []
    for label, data in model["classes"].items():
        cost,source = min((distance(path,t["path"]), t["source"]) for t in data["templates"])
        ranking.append({"label":label,"distance":cost,"limit":data["limit"],"template":source})
    ranking.sort(key=lambda row: (row["distance"],row["label"]))
    best, runner = ranking[:2]
    margin = (runner["distance"]-best["distance"])/max(runner["distance"],1e-12)
    reasons = []
    if best["distance"] > best["limit"]:
        reasons.append("outside-class-radius")
    if margin < model["min_margin"]:
        reasons.append("ambiguous-neighbors")
    return {"decision":"review" if reasons else "accept", "label":None if reasons else best["label"],
            "margin":margin,"min_margin":model["min_margin"],"reasons":reasons,"ranking":ranking}
