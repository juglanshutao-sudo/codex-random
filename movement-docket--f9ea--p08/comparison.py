"""Compare a checked guide against the director's recorded assignments."""
from collections import defaultdict

from schedule_io import compact


def seat_record(row):
    return dict(line=row.line, ns=row.ns, ew=row.ew, boards=compact(row.boards), copy=row.copy)


def table_index(rows):
    index = defaultdict(list)
    for row in rows:
        index[row.round, row.table].append(seat_record(row))
    return index


def compare(rules, guide, actual, report):
    old, new = table_index(guide), table_index(actual)
    changes = []
    for rnd in range(1, rules.rounds + 1):
        for table in rules.tables:
            before, after = old[rnd, table], new[rnd, table]
            if len(after) != 1:
                changed = ["assignments"]
            else:
                changed = [field for field in ("ns", "ew", "boards", "copy") if before[0][field] != after[0][field]]
            if changed:
                changes.append(dict(round=rnd, table=table, fields=changed, reference=before, observed=after))

    # Only strictly earlier rounds establish prior knowledge. Simultaneous double
    # bookings remain visible as collisions in the observed audit.
    lines = {r.line: r for r in actual}
    risks = []
    for finding in report["findings"]:
        if finding["code"] != "repeat-board":
            continue
        pair = finding["pair"]
        for site in finding["sites"]:
            prior = [s for s in finding["sites"] if s["round"] < site["round"]]
            if prior:
                row = lines[site["line"]]
                opponent = row.ew if pair == row.ns else row.ns
                risks.append(dict(**site, pair=pair, opponent=opponent, boards=finding["boards"], prior=prior))
    risks.sort(key=lambda item: (item["round"], item["table"], item["line"], item["pair"], item["boards"]))
    return dict(name=rules.name, changes=changes, replay_risk=risks, observed=report)


def compare_text(result):
    print(f"{result['name']} | {len(result['changes'])} changed table-round(s)")
    for change in result["changes"]:
        print(f"R{change['round']} T{change['table']} | {', '.join(change['fields'])}")
        for name in ("reference", "observed"):
            records = change[name]
            if not records:
                print(f"  {name}: no row")
            for row in records:
                print(f"  {name} line {row['line']}: NS {row['ns'] or '—'}, EW {row['ew'] or '—'}, "
                      f"boards {row['boards']} [{row['copy']}]")
    for risk in result["replay_risk"]:
        prior = ", ".join(f"R{s['round']} T{s['table']}" for s in risk["prior"])
        print(f"R{risk['round']} T{risk['table']} | pair {risk['pair']} vs {risk['opponent']} | "
              f"already assigned boards {compact(risk['boards'])} at {prior}")
