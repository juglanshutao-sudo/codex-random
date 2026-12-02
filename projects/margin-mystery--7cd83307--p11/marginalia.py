#!/usr/bin/env python3
"""Marginalia, a solo terminal deduction game. Python 3.10+, standard library."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile
from textwrap import fill

from bindery import BOOKS, WITNESSES, statement
from engine import Case, RuleError


def overview(case):
    book = BOOKS[case.edition]
    print(f"\nMARGINALIA  /  {book.title}\n{case.mode.upper()}   Case {case.seed}")
    print(fill(book.opening, 75))
    print("\nON THE BENCH")
    for letter, (name, mark) in zip(case.bench.letters, book.folios):
        print(f"  {letter}  {name:<8} {mark}")
    print("\nRestore the leaves from front cover to colophon. Enter help for the rules.")


def help_text():
    print("Every witness tells the truth. Each new question spends one interview.")
    for name, command, rule in WITNESSES.values():
        print(f"  {command:<10} {rule}\n             {name}")
    print("  ledger     Read the testimony gathered so far.")
    print("  hint       Ask the clerk for a budget-safe question, if one is left.")
    print("  bind ORDER Seal your one final answer, e.g. bind BADC (four folios).")
    print("  save PATH  Save here now and after future moves. Paths may contain spaces.")
    print("  quit       Close the desk. Use save first or launch play with --save PATH.")
    print("A certified binding matches the original and is forced by the evidence.")


def status(case):
    orders = case.worlds.bit_count()
    return (f"{case.left} interview{'s' if case.left != 1 else ''} left  /  "
            f"{orders} possible order{'s' if orders != 1 else ''}")


def ledger(case):
    if not case.entries:
        print("The ledger is blank.")
    for i, (q, answer) in enumerate(case.entries, 1):
        print(f"{i:>2}. {q}  {'YES' if answer else 'NO'}")
        print(fill(statement(case, q, answer), 75, initial_indent="    ", subsequent_indent="    "))
    print(status(case))


def close(case):
    report = case.proof()
    print(f"\n{report['status'].upper()}   {case.binding}")
    if report["status"] == "certified":
        print(BOOKS[case.edition].closing)
    elif report["status"] == "unproven":
        print("You found the original. The clerk cannot certify this much on a guess.")
    else:
        print(f"The binding must be lifted. The original reads {case.secret}.")
    print(f"Orders agreeing with every entry: {report['consistent_orders']}.")
    basis = ", ".join(map(str, report["minimum_entry_numbers"])) or "(blank ledger)"
    print(f"Smallest set of entries with the same force: {basis}.")
    if report["first_conflict"]:
        print(f"Entry {report['first_conflict']} contradicts your binding.")
    if report["alternative"]:
        print(f"Another reading consistent with the interviews: {report['alternative']}.")
    demonstrate(case, report)
    return report


def demonstrate(case, report):
    counter = report["distinguishing_interview"]
    if counter:
        line = counter["filed_entry"]
        heading = f"Filed entry {line}" if line else "An unasked interview (outside the budget)"
        craft = counter["witness"]
        folios = counter["folios"]
        print(f"{heading}: {craft} {folios}.")
        print(f"  Your binding {counter['submitted']} predicts {'YES' if counter['submitted_yes'] else 'NO'}.")
        print(f"  Reading {counter['comparison']} predicts {'YES' if counter['comparison_yes'] else 'NO'}.")
        q = case.bench.question(craft, folios)
        print(fill(statement(case, q, q.answers_yes(case.secret)), 75))
    if report["proof_without_each_entry"]:
        print("Remove one entry from the minimum proof and another reading appears:")
        for row in report["proof_without_each_entry"]:
            print(f"  Without #{row['omit_entry']}, the remaining proof admits {row['admitted_order']}.")


def write_case(path, case):
    path = Path(path)
    # Create the replacement alongside the target, preserving the old case on failure.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                         prefix=".marginalia-", delete=False) as f:
            tmp = f.name
            json.dump(case.record(), f, ensure_ascii=False, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    finally:
        if tmp is not None and os.path.exists(tmp):
            os.unlink(tmp)


def read_case(path):
    with open(path, "rb") as f:
        raw = f.read(16385)
    if len(raw) > 16384:
        raise RuleError("The replay exceeds 16 KiB.")
    return Case.restore(json.loads(raw.decode("utf-8")))


def interview(case, cmd, letters):
    q = case.bench.question(cmd, "".join(letters.split()).upper())
    answer = case.ask(q)
    print(fill(statement(case, q, answer), 75))
    print(f"Filed #{len(case.entries)}   {q}   {'YES' if answer else 'NO'}")
    if case.worlds.bit_count() == 1:
        print("One reading remains. Reconstruct it from the ledger and bind it.")
    elif case.left == 0:
        print("The witnesses have gone. Read the ledger and seal your best binding.")


def session(case, autosave):
    overview(case)
    help_text()
    if case.binding:
        ledger(case)
        close(case)
        return
    if case.entries:
        ledger(case)
    if autosave:
        write_case(autosave, case)
    unsaved = False
    while True:
        print(f"\n{status(case)}")
        try:
            line = input("bench> ").strip()
        except EOFError:
            print("\nDesk closed with unsaved changes." if unsaved else "\nDesk closed.")
            return
        if not line:
            continue
        parts = line.split(maxsplit=1)
        cmd, arg = parts[0].lower(), parts[1] if len(parts) == 2 else ""
        try:
            if case.binding and cmd not in ("save", "ledger", "quit"):
                raise RuleError("This binding is sealed. Use save PATH, ledger or quit.")
            if cmd in ("help", "ledger", "hint", "quit") and arg:
                raise RuleError(f"Use {cmd} by itself.")
            if cmd in WITNESSES:
                interview(case, cmd, arg)
            elif cmd == "bind":
                case.bind("".join(arg.split()).upper())
                close(case)
            elif cmd == "hint":
                ok, question = case.bench.plan(case.worlds, case.left)
                if question:
                    print(f"The clerk pencils in {question}. Both replies can still lead to proof.")
                elif ok:
                    print("The ledger already fixes the order. Read it back and bind.")
                else:
                    print("A guaranteed route has slipped away. An informative answer may still rescue the case.")
            elif cmd == "ledger":
                ledger(case)
            elif cmd == "help":
                help_text()
            elif cmd == "quit":
                if unsaved:
                    print("Desk closed with unsaved changes.")
                return
            elif cmd == "save" and arg:
                write_case(arg, case)
                autosave = arg
                unsaved = False
                print(f"Case saved to {arg}.")
            else:
                raise RuleError("Use ink, seam, fold, ledger, hint, bind, save or quit. Type help.")
        except (RuleError, OSError) as exc:
            print(f"Clerk: {exc}")
            continue
        if cmd in (*WITNESSES, "bind") and autosave:
            try:
                write_case(autosave, case)
                unsaved = False
            except OSError as exc:
                unsaved = True
                print(f"Autosave failed: {exc}")
                print("Your case is still at the desk. Use save PATH to keep the latest moves.")
        if case.binding and not unsaved:
            return


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="cmd")
    play = subs.add_parser("play", help="open a new commission")
    play.add_argument("--seed", help="1–64 letters, digits, dots, dashes or underscores")
    play.add_argument("--mode", choices=["apprentice", "binder"], default="apprentice")
    play.add_argument("--save", metavar="PATH", help="write the case at opening and after every move")
    resume = subs.add_parser("resume", help="reopen a replay and save subsequent moves to it")
    resume.add_argument("path")
    replay = subs.add_parser("replay", help="verify and read the recorded interviews")
    replay.add_argument("path")
    replay.add_argument("--json", action="store_true", help="print the evidence certificate as JSON")
    args = p.parse_args(argv)
    try:
        if args.cmd == "replay":
            case = read_case(args.path)
            if args.json:
                print(json.dumps(case.proof(), indent=2))
            else:
                overview(case)
                ledger(case)
                if case.binding:
                    close(case)
                else:
                    print("Unsealed. Continue this ledger with resume.")
        elif args.cmd == "resume":
            session(read_case(args.path), args.path)
        else:
            seed = getattr(args, "seed", None)
            case = Case(secrets.token_hex(3) if seed is None else seed,
                        getattr(args, "mode", "apprentice"))
            session(case, getattr(args, "save", None))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Cannot open the desk: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nDesk closed.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
