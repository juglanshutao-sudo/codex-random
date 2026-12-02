"""Device-space bounds of polynomial Bézier segments, with execution witnesses."""
import math


def stationary(values):
    """Interior roots of a quadratic/cubic Bézier's first derivative."""
    if len(values) < 3:
        return []
    differences = [y - x for x, y in zip(values, values[1:])]
    scale = max(map(abs, differences))
    if not scale:
        return []
    # Scale first so the quadratic discriminant works for very small shapes.
    d = [v / scale for v in differences]
    if len(d) == 2:
        a, b, c = 0., d[1] - d[0], d[0]
    else:
        a, b, c = d[0] - 2*d[1] + d[2], 2*(d[1]-d[0]), d[0]
    if not a:
        roots = [-c/b] if b else []
    else:
        disc = b*b - 4*a*c
        if disc < 0:
            return []
        # Use the product of the roots for the one suffering cancellation.
        q = -0.5 * (b + math.copysign(math.sqrt(disc), b))
        roots = [q/a, c/q] if q else [-b/(2*a)]
    return [t for t in roots if 0 < t < 1]


def at(points, t):
    """de Casteljau evaluation; preserve endpoints as emitted by the interpreter."""
    if t == 0:
        return points[0]
    if t == 1:
        return points[-1]
    level = points
    while len(level) > 1:
        level = [[(1-t)*a[0] + t*b[0], (1-t)*a[1] + t*b[1]] for a,b in zip(level,level[1:])]
    return level[0]


def enclosing(boxes):
    boxes = [box for box in boxes if box is not None]
    if not boxes:
        return None
    return [min(box[0] for box in boxes), min(box[1] for box in boxes),
            max(box[2] for box in boxes), max(box[3] for box in boxes)]


def record_segment(layer, points, event):
    xs, ys = zip(*points)
    controls = [min(xs), min(ys), max(xs), max(ys)]
    layer["control_box"] = enclosing([layer["control_box"], controls])
    candidates = sorted({0., 1., *stationary(xs), *stationary(ys)})
    for t in candidates:
        xy = at(points, t)
        marker = {"step": event["step"], "line": event["line"], "t": t, "device": xy}
        for key, dim, sign in (("x_min",0,1),("y_min",1,1),("x_max",0,-1),("y_max",1,-1)):
            previous = layer["extrema"].get(key)
            if previous is None or sign * xy[dim] < sign * previous["device"][dim]:
                layer["extrema"][key] = marker
    layer["drawn_segments"] += 1


def bounds(events):
    """Count paths regardless of paint; report the locus of the drawn centerlines."""
    paths = []
    current = start = None
    drew = False
    for event in events:
        if event["op"] == "path":
            paths.append({"name":event["args"][0], "open_step":event["step"], "drawn_segments":0,
                          "control_box":None, "extrema":{}})
            current = start = None
            drew = False
        segment = event["segment"]
        if segment is None:
            continue
        op, *points = segment
        if op == "M":
            start = current = points[0]
            drew = False
            continue
        if op == "Z":
            if drew:
                record_segment(paths[-1], [current,start], event)
            current = start
            drew = False
        else:
            record_segment(paths[-1], [current, *points], event)
            current = points[-1]
            drew = True
    for layer in paths:
        extremes = layer["extrema"]
        layer["geometry_box"] = ([extremes["x_min"]["device"][0], extremes["y_min"]["device"][1],
                                  extremes["x_max"]["device"][0], extremes["y_max"]["device"][1]]
                                 if extremes else None)
    return {"geometry_box":enclosing(p["geometry_box"] for p in paths),
            "control_box":enclosing(p["control_box"] for p in paths), "paths":paths}
