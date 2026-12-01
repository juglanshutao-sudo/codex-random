#!/usr/bin/env python3
"""Cairn Pass | a local Kalah table."""
import argparse
import sys

from endgame import report
from journal import Journal, SEATS
from kalah import DEPTHS, END, NAMES, STARTS, choose, describe, legal, sow

HELP = """Enter a pit number 1-6 to sow. The numbers increase toward your store.
preview 3   Inspect the landing, capture and next turn before choosing.
hint        Ask the search player for a move at the current level.
study       Compare exact finals for every pit when at most 8 seeds remain.
undo / redo Step between human decisions, including computer replies.
history     Read the move record up to this position.
save FILE   Create a new replay including redo history. Spaces in paths work.
resave FILE Replace an existing, valid Cairn Pass replay with this game.
board       Show the board again.   list  Read both banks in pit order.
rules       Explain the rules.       quit  Leave this session."""

RULES = """Win by collecting the most seeds in your store.
Choose a nonempty pit on your bank. Sow its seeds one at a time,
toward your store, then along the other bank. Skip their store.
Landing in your store earns another move. Landing in an empty
pit of yours takes that seed plus the seeds directly opposite,
provided the opposite pit has seeds. As soon as either bank is
empty, sweep each bank into its own store and compare scores."""


def result(state):
    s, n = state.board[6], state.board[13]
    verdict = "Draw" if s == n else f"{NAMES[0 if s > n else 1]} wins"
    return f"{verdict}. South {s}, North {n}."


def render(state, linear=False):
    b = state.board
    if linear:
        lines = []
        for side in (0, 1):
            base = side * 7
            counts = ", ".join(f"{i + 1}={b[base+i]}" for i in range(6))
            lines.extend([f"{NAMES[side]} store {b[base+6]}", f"Pits {counts}"])
    else:
        def row(numbers):
            return "  ".join(f"{n:>2}" for n in numbers)
        lines = [
            "          NORTH  <--- sow",
            " Pit      " + row(range(6, 0, -1)),
            "          " + row(b[7:13][::-1]),
            f"[N {b[13]:>2}]  " + "-" * 26 + f"  [S {b[6]:>2}]",
            "          " + row(b[:6]),
            " Pit      " + row(range(1, 7)),
            "          SOUTH  sow --->",
        ]
    if state.side == END:
        lines.append(result(state))
    else:
        choices = " ".join(map(str, legal(state)))
        lines.append(f"{NAMES[state.side]} to sow | legal pits {choices}")
    return "\n".join(lines)


def print_history(game, stop):
    if not stop:
        print("Opening position.")
    for i in range(stop):
        print(f"{i+1:>3}. {describe(game.positions[i], game.events[i])}")


def interact(game, linear):
    print(f"CAIRN PASS  /  Kalah\n{game.start.title()} opening | human: {game.seat} | search: {game.level}")
    print("Enter a pit, or type help.\n")
    while True:
        state = game.current
        print(render(state, linear))
        if state.side != END and not game.human(state):
            decision = choose(state, DEPTHS[game.level])
            event = game.play(decision.pit)
            print(f"\nComputer: {describe(state, event)}\n")
            continue
        try:
            raw = input(f"{NAMES[state.side] if state.side != END else 'Finished'} > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        cmd, _, argument = raw.partition(" ")
        cmd, argument = cmd.lower(), argument.strip()
        try:
            if cmd in ("q", "quit", "exit"):
                return
            if cmd in ("h", "help", "?"):
                print(HELP)
            elif cmd == "rules":
                print(RULES)
            elif cmd == "list":
                print(render(state, True))
            elif cmd == "history":
                print_history(game, game.cursor)
            elif cmd in ("undo", "redo"):
                getattr(game, cmd)()
                print(f"Move {game.cursor} of {len(game.events)}.")
            elif cmd in ("save", "resave"):
                if not argument:
                    raise ValueError("Supply a file path, e.g. save match.json")
                game.save(argument, replace_game=cmd == "resave")
                print(f"Saved {game.cursor}/{len(game.events)} moves to {argument}.")
            elif cmd == "study":
                print(report(state))
            elif cmd == "hint":
                decision = choose(state, DEPTHS[game.level])
                print(f"Hint: {describe(state, sow(state, decision.pit))}")
                print(f"Searched {decision.visited} nodes, up to {DEPTHS[game.level]} sows.")
            elif cmd == "preview":
                event = sow(state, int(argument))
                message = describe(state, event)
                if event.after.side == END:
                    message += " " + result(event.after)
                elif event.after.side != state.side:
                    message += f" {NAMES[event.after.side]} would sow next."
                print("Preview: " + message)
            elif cmd in ("", "board"):
                pass
            elif cmd in tuple("123456") and not argument:
                print(describe(state, game.play(int(cmd))))
            else:
                raise ValueError("Enter a legal pit or type help.")
        except (ValueError, OSError) as exc:
            print(f"Could not complete command: {exc}")
        print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", choices=STARTS, default="classic", help="3, 4 or 6 seeds per pit")
    parser.add_argument("--first", choices=("south", "north"), default="south")
    parser.add_argument("--seat", choices=SEATS, default="south", help="human side; 'both' for local two-player")
    parser.add_argument("--level", choices=DEPTHS, default="guide")
    parser.add_argument("--linear", action="store_true", help="list counts in spoken pit order")
    io = parser.add_mutually_exclusive_group()
    io.add_argument("--load", metavar="FILE", help="continue at the saved cursor")
    io.add_argument("--replay", metavar="FILE", help="print a recorded game and exit")
    io.add_argument("--endgame", metavar="FILE", help="compare exact endgame moves at the saved cursor")
    parser.add_argument("--at", type=int, metavar="MOVE", help="select a move count for replay or endgame analysis")
    args = parser.parse_args()
    if args.at is not None and not (args.replay or args.endgame):
        parser.error("--at requires --replay or --endgame")
    try:
        if args.replay or args.endgame:
            game = Journal.load(args.replay or args.endgame)
            default_stop = game.cursor if args.endgame else len(game.events)
            stop = default_stop if args.at is None else args.at
            if not 0 <= stop <= len(game.events):
                raise ValueError(f"Choose a replay position from 0 to {len(game.events)}.")
            state = game.positions[stop]
            if args.endgame:
                analysis = report(state)
                print(f"CAIRN PASS  /  endgame | move {stop} of {len(game.events)}")
                print(render(state, args.linear))
                print(analysis)
            else:
                print(f"CAIRN PASS  /  replay | move {stop} of {len(game.events)}")
                print_history(game, stop)
                print(render(state, args.linear))
        else:
            game = Journal.load(args.load) if args.load else Journal(args.start, args.first, args.seat, args.level)
            interact(game, args.linear)
    except (ValueError, OSError) as exc:
        print(f"Cairn Pass: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
