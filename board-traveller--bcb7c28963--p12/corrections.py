"""Trace score-slip changes through their board comparisons and session standings."""
from collections import defaultdict


SLIP = ("contract", "declarer", "tricks")
COMPARISON = ("ns_raw", "played_tables", "lower", "equal", "higher", "ns_mp", "ew_mp", "top")
STANDING = ("mp", "top", "percentage", "counted", "rank")


def take(record, fields):
    return {field: record[field] for field in fields}


def correction_report(before, after):
    if before["plan_sha256"] != after["plan_sha256"]:
        raise ValueError("movement changed during comparison; use a stable copy")
    changed_sessions = []
    for original, revised in zip(before["sessions"], after["sessions"]):
        boards = defaultdict(list)
        contributing = defaultdict(set)
        for old, new in zip(original["travel"], revised["travel"]):
            direct = take(old, SLIP) != take(new, SLIP)
            if not direct and take(old, COMPARISON) == take(new, COMPARISON):
                continue
            boards[old["board"]].append({
                **take(old, ("round", "table", "ns", "ew")),
                "cause": "corrected slip" if direct else "same-board comparison",
                "before": take(old, ("score_line",) + SLIP + COMPARISON),
                "after": take(new, ("score_line",) + SLIP + COMPARISON)})
            for side in ("ns", "ew"):
                k = side + "_mp"
                if old[k] != new[k] or (old["top"] != new["top"] and new[k] is not None):
                    contributing[side, old[side]].add(old["board"])
        if not boards:
            continue
        directions = {}
        for side in ("ns", "ew"):
            old_dir, new_dir = original[side], revised[side]
            revised_pairs = {p["pair"]:p for p in new_dir["pairs"]}
            pairs = []
            for old in sorted(old_dir["pairs"], key=lambda p: p["pair"]):
                pair = old["pair"]
                start = take(old, STANDING)
                end = take(revised_pairs[pair], STANDING)
                board_ids = sorted(contributing[side, pair])
                if start == end and not board_ids:
                    continue
                reasons = []
                if board_ids:
                    reasons.append("board contribution changed")
                if old_dir["status"] != new_dir["status"]:
                    reasons.append("field ranking eligibility changed")
                elif start["rank"] != end["rank"] and start["mp"] == end["mp"] and start["top"] == end["top"]:
                    reasons.append("other pairs moved in the standings")
                pairs.append({"pair":pair, "boards":board_ids, "causes":reasons,
                              "before":start, "after":end})
            directions[side] = {"before":old_dir["status"], "after":new_dir["status"],
                                "reason_after":new_dir["reason"], "pairs":pairs}
        changed_sessions.append({"session":original["session"],
                                 "boards":[{"board":b, "rows":rows} for b,rows in boards.items()],
                                 **directions})
    return {"format":"board-traveller/corrections-1", "plan_sha256":before["plan_sha256"],
            "before_sha256":before["results_sha256"], "after_sha256":after["results_sha256"],
            "sessions":changed_sessions}


def render_corrections(doc):
    def val(v):
        return "—" if v is None else str(v)

    def slip(r):
        return " ".join(val(r[k]) for k in SLIP)

    def summary(r):
        counts = "/".join(val(r[k]) for k in ("lower", "equal", "higher"))
        return (f"NS raw {val(r['ns_raw'])}, W/T/L {counts}, "
                f"MP(NS/EW) {val(r['ns_mp'])}/{val(r['ew_mp'])}, top {r['top']}")

    if not doc["sessions"]:
        print("No score-slip or scoring changes.")
    for s in doc["sessions"]:
        print(f"Session {s['session']}")
        for b in s["boards"]:
            print(f"Board {b['board']}")
            for r in b["rows"]:
                old, new = r["before"], r["after"]
                print(f"  Round {r['round']} table {r['table']}  NS {r['ns']}, EW {r['ew']}  [{r['cause']}]")
                if r["cause"] == "corrected slip":
                    print(f"    line {old['score_line']}: {slip(old)} -> line {new['score_line']}: {slip(new)}")
                print(f"    {summary(old)} -> {summary(new)}")
        for side in ("ns", "ew"):
            d = s[side]
            print(f"{side.upper()} standings: {d['before']} -> {d['after']}")
            if d["reason_after"]:
                print(f"  {d['reason_after']}")
            if not d["pairs"]:
                print("  No change.")
            for p in d["pairs"]:
                old, new = p["before"], p["after"]
                print(f"  Pair {p['pair']}: {old['mp']}/{old['top']} -> {new['mp']}/{new['top']}; "
                      f"rank {val(old['rank'])} -> {val(new['rank'])}; {', '.join(p['causes'])}"
                      + (" (board " + ", ".join(map(str,p['boards'])) + ")" if p["boards"] else ""))
