"""Write cut coordinates and audit a submitted certificate against the original order."""
from collections import Counter
from stock import MAX_BUDGET, canonical, fields, integer, search

FORMAT = "stock-ledger/3"
SEARCH_VERSIONS = {"stock-ledger/1": 1, "stock-ledger/2": 2, FORMAT: 3}


def totals(boards, job):
    raw = sum(b["length"] for b in boards)
    parts = sum(c["end"] - c["start"] for b in boards for c in b["cuts"])
    passes = sum((b["left_trim"] > 0) + (b["right_trim"] > 0) +
                 sum(c["separation"] == "saw" for c in b["cuts"]) for b in boards)
    allowances = sum(b["left_trim"] + b["right_trim"] for b in boards)
    trim_passes = sum((b["left_trim"] > 0) + (b["right_trim"] > 0) for b in boards)
    return {"drawn": raw, "boards": len(boards), "finished": parts, "passes": passes,
            "sawdust": passes * job.kerf, "trim_scrap": allowances - trim_passes * job.kerf,
            "remnants": sum(b["remainder"] for b in boards),
            "yield_percent": round(100 * parts / raw, 3) if raw else None}


def make_certificate(job, plan, report):
    result = {"format": FORMAT, "job_sha256": job.digest, "unit": job.unit,
              "search": report, "boards": None, "totals": None}
    if plan is None:
        return result
    boards = []
    for i, row in plan:
        board = job.boards[i]
        cursor, end = board.left, board.length - board.right
        cuts = []
        for p in row:
            name, length, _ = job.parts[p]
            finish = cursor + length
            exact = finish == end
            next_start = finish if exact else finish + job.kerf
            cuts.append({"part": name, "start": cursor, "end": finish, "next_start": next_start,
                         "separation": "stock_end" if exact else "saw"})
            cursor = next_start
        boards.append({"id": board.id, "length": board.length, "left_trim": board.left,
                       "right_trim": board.right, "cuts": cuts, "remainder": end - cursor})
    result.update(boards=boards, totals=totals(boards, job))
    return result


def verify(job, cert, replay=True, replay_limit=MAX_BUDGET):
    fields(cert, "format job_sha256 unit search boards totals", "certificate")
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    require(type(cert["format"]) is str and cert["format"] in SEARCH_VERSIONS,
            "unknown stock-ledger certificate format")
    require((cert["job_sha256"], cert["unit"]) == (job.digest, job.unit),
            "certificate job fingerprint or unit disagrees")
    report = cert["search"]
    fields(report, "status budget work complete", "search")
    limit = integer(report["budget"], 0, MAX_BUDGET, "search budget")
    integer(report["work"], 0, limit, "search work")
    status = report["status"]
    require(status in ("optimal", "feasible", "unknown", "infeasible"), "invalid search status")
    require(report["complete"] is (status in ("optimal", "infeasible")), "status and completeness disagree")
    boards = cert["boards"]
    has_plan = status in ("feasible", "optimal")
    require((type(boards) is list) if has_plan else (boards is None and cert["totals"] is None),
            "status and existence of a complete plan disagree")
    if has_plan:
        stock = {b.id: b for b in job.boards}
        parts = {name: length for name, length, _ in job.parts}
        counts = Counter()
        seen = set()
        for board in boards:
            fields(board, "id length left_trim right_trim cuts remainder", "board")
            ident = board["id"]
            require(type(ident) is str and ident in stock and ident not in seen, "unknown or reused board")
            seen.add(ident)
            source = stock[ident]
            for key, expected in (("length", source.length), ("left_trim", source.left), ("right_trim", source.right)):
                require(type(board[key]) is int and board[key] == expected, f"{ident}: forged {key}")
            cursor, stop = source.left, source.length - source.right
            require(type(board["cuts"]) is list and board["cuts"], f"{ident}: unused board in plan")
            for cut in board["cuts"]:
                fields(cut, "part start end next_start separation", "cut")
                part = cut["part"]
                require(type(part) is str and part in parts, f"{ident}: unknown part")
                for key in ("start", "end", "next_start"):
                    integer(cut[key], 0, source.length, f"{ident} {key}")
                require(cut["start"] == cursor and cut["end"] - cursor == parts[part],
                        f"{ident}: position or finished length disagrees for {part}")
                end = cut["end"]
                action = "stock_end" if end == stop else "saw"
                cursor = end + (job.kerf if action == "saw" else 0)
                require(cut["separation"] == action and cut["next_start"] == cursor <= stop,
                        f"{ident}: separation runs past usable end or wrong kerf")
                counts[part] += 1
            require(type(board["remainder"]) is int and board["remainder"] == stop - cursor,
                    f"{ident}: remaining tail disagrees")
        require(counts == {name: qty for name, _, qty in job.parts}, "finished counts disagree with order")
        expected = totals(boards, job)
        require(canonical(expected) == canonical(cert["totals"]), "material totals or yield disagree")
        require(expected["drawn"] == sum(expected[k] for k in ("finished", "trim_scrap", "sawdust", "remnants")),
                "material does not balance")
    if replay:
        require(limit <= replay_limit, "declared search budget exceeds verifier replay limit")
        plan, actual = search(job, limit, version=SEARCH_VERSIONS[cert["format"]])
        require(canonical(actual) == canonical(report), "replayed search disagrees with proof status or work")
        if has_plan:
            cost = (sum(job.boards[i].length for i, _ in plan), len(plan))
            require(cost == (cert["totals"]["drawn"], len(boards)), "replayed objective disagrees")
    return status


def sheet(job, cert):
    r = cert["search"]
    lines = [f"STOCK LEDGER    {r['status'].upper()}    units: {job.unit}",
             f"Full-width kerf {job.kerf}   |   search {r['work']}/{r['budget']} work units"]
    if cert["boards"] is None:
        lines.append("No complete cut sheet available.")
        return "\n".join(lines)
    for b in cert["boards"]:
        lines.extend(["", f"{b['id']}   raw {b['length']}   reserve trims L {b['left_trim']} / R {b['right_trim']}",
                      "  part                  start        end    next start   separation"])
        for c in b["cuts"]:
            lines.append(f"  {c['part']:<18} {c['start']:>8} {c['end']:>10} {c['next_start']:>13}   {c['separation']}")
        lines.append(f"  Remaining tail {b['remainder']} {job.unit}")
    t = cert["totals"]
    lines.extend(["", f"Drawn {t['drawn']} = finished {t['finished']} + sawdust {t['sawdust']} + trim scrap {t['trim_scrap']} + remnants {t['remnants']}",
                  f"Boards {t['boards']}   |   saw passes {t['passes']}   |   yield {t['yield_percent'] if t['yield_percent'] is not None else 'n/a'}"
                  + ("%" if t['yield_percent'] is not None else "")])
    used = {b["id"] for b in cert["boards"]}
    lines.append("Untouched: " + (", ".join(b.id for b in job.boards if b.id not in used) or "(none)"))
    return "\n".join(lines)
