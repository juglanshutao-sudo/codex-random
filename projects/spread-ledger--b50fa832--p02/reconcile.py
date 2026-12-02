"""All optimal monotone collation assignments, without enumerating tracebacks."""
from array import array
import csv

STATUSES = {"present", "blank_required", "blank_optional", "source_missing"}
FIELDS = ("source_id", "section", "label", "source_status", "reel", "frame", "note")


def read_sheet(path):
    with open(path, encoding="utf-8-sig", newline="") as infile:
        reader = csv.DictReader(infile, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)) or set(headers) != set(FIELDS):
            raise ValueError("CSV needs exactly these unique columns: " + ", ".join(FIELDS))
        ids, rows = set(), []
        for raw in reader:
            if None in raw or None in raw.values():
                raise ValueError(f"wrong field count near CSV line {reader.line_num}")
            row = {k: v.strip() for k, v in raw.items()}
            ident = row["source_id"]
            if not ident or ident in ids or row["source_status"] not in STATUSES:
                raise ValueError(f"invalid or duplicate source ID / source status near CSV line {reader.line_num}")
            if row["frame"] and not row["reel"]:
                raise ValueError(f"{ident}: a frame needs a reel identifier")
            ids.add(ident)
            rows.append(row)
        if not rows:
            raise ValueError("empty collation sheet")
        return rows


def score_pair(source, page, anchor):
    def both(key):
        return bool(source[key] and page[key])
    frame = all(both(k) and source[k] == page[k] for k in ("reel","frame"))
    if any(both(k) and source[k] != page[k] for k in ("reel","frame")):
        return 0
    section = both("section") and source["section"] == page["section"]
    label = both("label") and source["label"] == page["label"]
    if frame:
        return anchor + int(label) * 2 + int(section)
    if not label or (both("section") and not section):
        return 0
    return 2 + int(section)


def mapping_examples(weights, post, limit=8):
    """Walk distinct optimal source assignments, merging all orders of gap moves."""
    n = len(weights)
    m = len(post[0]) - 1

    def options(i, start):
        target = post[i][start]
        for j in range(start, m):
            weight = weights[i][j]
            if weight and weight + post[i+1][j+1] == target:
                yield j + 1, j + 1
        if post[i+1][start] == target:
            yield None, start

    if n == 0:
        return {"examples": [[]], "complete": True}
    stack = [options(0, 0)]
    path = []
    examples = []
    while stack:
        for position, start in stack[-1]:
            path.append(position)
            if len(path) < n:
                stack.append(options(len(path), start))
            else:
                if len(examples) == limit:
                    return {"examples": examples, "complete": False}
                examples.append(path.copy())
                path.pop()
            break
        else:
            stack.pop()
            if path:
                path.pop()
    return {"examples": examples, "complete": True}


def solve(source, pages, with_examples=False):
    n, m = len(source), len(pages)
    if (n+1)*(m+1) > 1_000_000:
        raise ValueError("alignment exceeds one million DP cells; supply one issue at a time")
    anchor = 3 * min(n, m) + 1
    weights = [[score_pair(row, page, anchor) for page in pages] for row in source]
    def matrix():
        return [array("q", [0]) * (m+1) for _ in range(n+1)]
    pre, post = matrix(), matrix()
    for i in range(n):
        for j in range(m):
            pre[i+1][j+1] = max(pre[i][j+1], pre[i+1][j], pre[i][j] + weights[i][j])
    for i in reversed(range(n)):
        for j in reversed(range(m)):
            post[i][j] = max(post[i+1][j], post[i][j+1], post[i+1][j+1] + weights[i][j])
    best = pre[n][m]
    sources = [[] for _ in source]
    deliveries = [[] for _ in pages]
    for i, weights_i in enumerate(weights):
        for j, weight in enumerate(weights_i):
            if weight and pre[i][j] + weight + post[i+1][j+1] == best:
                sources[i].append(j+1)
                deliveries[j].append(i)
    source_skip = [any(pre[i][j]+post[i+1][j] == best for j in range(m+1)) for i in range(n)]
    page_skip = [any(pre[i][j]+post[i][j+1] == best for i in range(n+1)) for j in range(m)]
    margins = (sources, deliveries, source_skip, page_skip)
    return margins, mapping_examples(weights, post) if with_examples else None


def assign(source, pages):
    return solve(source, pages)[0]


def reconcile_issue(source, pages):
    margins, mappings = solve(source, pages, with_examples=True)
    candidates, deliveries, source_skip, page_skip = margins
    mappings["source_order"] = [row["source_id"] for row in source]
    rows = []
    for row, positions, skipped in zip(source, candidates, source_skip):
        state = row["source_status"]
        reasons = []
        if not positions:
            status = {"source_missing":"source_gap", "blank_optional":"blank_omitted"}.get(state,"unplaced_source")
            reasons.append({"source_gap":"The collation sheet records a pre-existing gap.",
                            "blank_omitted":"The supplied agreement permits omission of this blank.",
                            "unplaced_source":"No optimal pairing. Inspect for a missing scan, changed order or insufficient identifiers."}[status])
        elif len(positions) > 1 or skipped:
            status = "ambiguous"
            reasons.append("Possible delivery positions: " + ", ".join(map(str, positions)) + ".")
            if skipped:
                reasons.append("This source row may be unpaired in an equally good mapping.")
            for pos in positions:
                others = [source[i]["source_id"] for i in deliveries[pos-1] if source[i]["source_id"] != row["source_id"]]
                if others:
                    reasons.append(f"Position {pos} can be assigned to only one source row; "
                                   "other candidates: " + ", ".join(others) + ".")
        else:
            page = pages[positions[0]-1]
            status = "matched"
            for key in ("section","label"):
                if row[key] and page[key] and row[key] != page[key]:
                    reasons.append(f"Frame matches, but {key} differs: {row[key]} / {page[key]}.")
            if state == "source_missing":
                reasons.append("The source gap has a matching delivery record. Inspect for replacement or placeholder.")
            if reasons:
                status = "contradiction"
            elif page["issues"]:
                status = "inspect_delivery"
            reasons.extend(page["issues"])
            if not reasons:
                reasons.append("Unique optimal metadata pairing.")
        rows.append(dict(**row, status=status, positions=positions, may_be_unmatched=skipped, reasons=reasons))
    for page, indices, skip in zip(pages, deliveries, page_skip):
        page["source_candidates"] = [source[i]["source_id"] for i in indices]
        page["may_be_extra"] = skip
        if not indices:
            rows.append(dict(**{k:"" for k in FIELDS}, status="unplaced_delivery",
                             positions=[page["position"]], may_be_unmatched=True,
                             reasons=["No collation row has an optimal pairing with this delivery position."]))
    return rows, mappings


def crosswalk(source, pages):
    return reconcile_issue(source, pages)[0]
