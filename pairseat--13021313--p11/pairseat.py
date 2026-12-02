#!/usr/bin/env python3
"""Pairseat • curate a shortlist one comparison at a time."""
import argparse
import csv
import json
import sqlite3
import sys
from contextlib import closing

from model import PRECISION, analyze, contrast
from store import connect, create, snapshot, undo, vote


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", default="pairseat.db", help="local SQLite session (default: pairseat.db)")
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="create a fresh session from a UTF-8 CSV")
    init.add_argument("csv")
    init.add_argument("--question", required=True, help="the same curatorial criterion for every pair")
    sub.add_parser("rank", help="show ranking, uncertainty and disagreements")
    sub.add_parser("suggest", help="explain the next recommended pair")
    pair = sub.add_parser("contrast", help="inspect the score gap and judgment trail between any two candidates")
    pair.add_argument("a")
    pair.add_argument("b")
    pair.add_argument("--json", action="store_true", help="emit all active votes behind the example path")
    manual = sub.add_parser("vote", help="record a comparison using candidate IDs")
    manual.add_argument("winner")
    manual.add_argument("loser")
    choose = sub.add_parser("choose", help="judge one recommended pair interactively")
    revoke = sub.add_parser("undo", help="revoke a vote and retain its original record")
    revoke.add_argument("id", type=int, nargs="?", help="vote number (default: latest active)")
    for cmd in (manual, choose, revoke):
        cmd.add_argument("--note", default="", help="reason to retain in the journal")
    export = sub.add_parser("export", help="write a JSON audit to stdout or a new file")
    export.add_argument("--out", help="create this new file")
    return p


def show_rank(session, result):
    print(session["question"])
    groups = len(result["components"])
    print(f"{result['active_votes']} active judgments | {groups} comparison group(s).")
    if groups > 1:
        print("Disconnected groups: ranks apply within each group only. Compare across groups to connect them.")
    print("Group  Rank  Score    Approx. 95% score interval  Votes  Candidate")
    for r in result["rankings"]:
        lo, hi = r["interval95"]
        print(f"{r['group']:>5} {r['rank']:>5} {r['score']:>7.3f}   [{lo:>7.3f}, {hi:>7.3f}]      "
              f"{r['votes']:>4}   {r['id']}  {r['label']}")
    print("Scores are log preference strengths. Intervals use a local Gaussian posterior approximation.")
    for d in result["opposing"]:
        print(f"Split judgments: {d['a']} vs {d['b']} — {d['a_wins']} / {d['b_wins']} wins.")
    if result["majority_cycle"]:
        print("Majority cycle (each beats the next): " + " > ".join(result["majority_cycle"]))
    print("Use 'contrast A B' to inspect a gap, 'choose' to judge again, or 'export' for the full audit.")


def show_contrast(r):
    a, b = r["a"], r["b"]
    print(r["question"])
    print(f"{a} ({r['label_a']}) versus {b} ({r['label_b']})")
    print(f"Direct active judgments: {r['a_wins']} for {a}, {r['b_wins']} for {b}.")
    if r["basis"] == "disconnected":
        print("Separate comparison groups. A judgment linking the groups is needed to read this gap.")
        return
    lo, hi = r["interval95"]
    print(f"Fitted log-strength gap ({a} minus {b}): {r['difference']:+.3f}, "
          f"approx. 95% interval [{lo:+.3f}, {hi:+.3f}].")
    if lo <= 0 <= hi:
        print("Either ordering remains plausible: zero lies within the interval.")
    else:
        print(f"The interval favors {a if lo > 0 else b} under the fitted model.")
    print(f"Approx. posterior probability that {a} has greater strength: {r['p_higher']:.1%}.")
    print("One observed path through the comparison graph. The fit uses the whole connected group.")
    for edge in r["route"]:
        print(f"  {edge['a']} — {edge['b']}  ({edge['a_wins']} / {edge['b_wins']} wins)")
        for v in edge["votes"][:3]:
            reason = f"  {v['note']}" if v["note"] else ""
            print(f"    #{v['id']} {v['winner']} > {v['loser']}{reason}")
        if len(edge["votes"]) > 3:
            print(f"    {len(edge['votes'])-3} more active judgments in --json.")


def next_pair(items, session, result, explain):
    pair = result["suggested"]
    by_id = {i["id"]: i for i in items}
    print(session["question"])
    for key, button in (("a", "1"), ("b", "2")):
        i = by_id[pair[key]]
        print(f"[{button}] {i['id']}  {i['label']}" + (f"  |  {i['detail']}" if i["detail"] else ""))
    if explain:
        reason = "Connect two evidence groups" if pair["bridge"] else "Reduce uncertainty in the connected ranking"
        print(f"{reason}. Previous direct comparisons: {pair['previous_comparisons']}.")
        print(f"Score-difference SD {pair['difference_sd']:.3f}, approximate information gain "
              f"{pair['logdet_gain']:.4f} nats.")
    return pair


def run(args):
    if args.command == "init":
        count = create(args.db, args.question, args.csv)
        print(f"Created session with {count} candidates. Use 'choose' to begin.")
        return
    with closing(connect(args.db)) as db:
        if args.command == "vote":
            event_id = vote(db, args.winner, args.loser, args.note)
            print(f"Recorded judgment #{event_id}: {args.winner} > {args.loser}.")
            return
        if args.command == "undo":
            print(f"Undid judgment #{undo(db, args.id, args.note)}. The journal retains both events.")
            return
        session, items, events, active = snapshot(db)
        if args.command == "contrast":
            report = contrast(items, active, args.a, args.b)
            report["question"] = session["question"]
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                show_contrast(report)
            return
        result = analyze(items, active)
        if args.command == "rank":
            show_rank(session, result)
        elif args.command in {"suggest", "choose"}:
            pair = next_pair(items, session, result, args.command == "suggest")
            if args.command == "choose":
                answer = input("Prefer 1 or 2? [q to leave] ").strip().lower()
                if answer in {"q", ""}:
                    print("Session closed without a judgment.")
                    return
                if answer not in {"1","2"}:
                    raise ValueError("enter 1, 2 or q; no vote recorded")
                winner, loser = (pair["a"], pair["b"]) if answer == "1" else (pair["b"], pair["a"])
                print(f"Recorded judgment #{vote(db, winner, loser, args.note)}: {winner} > {loser}.")
        elif args.command == "export":
            audit = dict(format="pairseat-audit-1", session=session, candidates=items, events=events,
                         active_vote_ids=[v["id"] for v in active],
                         model=dict(name="Bradley-Terry MAP", gaussian_prior_precision=PRECISION,
                                    uncertainty="Laplace inverse Hessian",
                                    rank_scope="within connected comparison components",
                                    selection="bridge first, then local log-determinant gain"),
                         analysis=result)
            payload = json.dumps(audit, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            if args.out:
                with open(args.out, "x", encoding="utf-8") as f:
                    f.write(payload)
                print(f"Wrote audit to {args.out}.")
            else:
                print(payload, end="")


if __name__ == "__main__":
    try:
        run(parser().parse_args())
    except EOFError:
        print("\nSession closed without a judgment.")
    except (ValueError, OSError, sqlite3.Error, csv.Error) as error:
        sys.exit(f"Pairseat: {error}")
