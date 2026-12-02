#!/usr/bin/env python3
"""An offline double-out checkout game, replay reader and strategy coach."""
import argparse
import json
import os
from pathlib import Path
import secrets
import sys
import tempfile

from board import AIMS, Model, State, settle, status
from coach import Coach, chart_aim, chart_chance, readout, route
from practice import read_training


def read(path):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj
    try:
        return json.loads(Path(path).read_text(encoding="utf8"), object_pairs_hook=unique)
    except RecursionError as error:
        raise ValueError("excessive JSON nesting") from error


def require_int(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{label} must be an integer in {low}..{high}")
    return value


class Leg:
    def __init__(self, score, visits, seed, model):
        self.score = require_int(score, 2, 170, "score")
        self.limit = require_int(visits, 1, 6, "visits")
        self.seed = require_int(seed, 0, 2**63 - 1, "seed")
        self.state = State(score, score, 3, visits)
        self.model = model
        self.events = []
        self.coach = Coach(model)

    def throw(self, aim):
        if status(self.state) != "PLAYING":
            raise ValueError("leg has ended")
        if aim not in AIMS:
            raise ValueError("choose S1..S20, D1..D20, T1..T20, SB or DB")
        st = self.state
        hit = self.model.sample(aim, self.seed, len(self.events))
        self.state, outcome = settle(st, hit)
        self.events.append({"visit": self.limit - st.visits + 1, "dart": 4 - st.darts,
                            "start": st.start, "before": st.left, "aim": aim, "hit": hit,
                            "result": outcome, "after": self.state.left})
        return self.events[-1]

    def save(self, path):
        data = {"format": "dartbook-1", "score": self.score, "visits": self.limit,
                "seed": self.seed, "profile": self.model.config, "events": self.events}
        path = Path(path)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf8", dir=path.parent,
                                         prefix=".dartbook-", delete=False) as f:
            try:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")
                f.flush()
                os.fsync(f.fileno())
            except BaseException:
                os.unlink(f.name)
                raise
        try:
            os.replace(f.name, path)
        finally:
            Path(f.name).unlink(missing_ok=True)

    @classmethod
    def load(cls, path):
        data = read(path)
        if not isinstance(data, dict) or data.get("format") != "dartbook-1":
            raise ValueError("unknown save format")
        if set(data) != {"format", "score", "visits", "seed", "profile", "events"}:
            raise ValueError("incomplete or unknown save fields")
        leg = cls(data["score"], data["visits"], data["seed"], Model(data["profile"]))
        if not isinstance(data["events"], list) or len(data["events"]) > leg.limit * 3:
            raise ValueError("invalid event list")
        for i, expected in enumerate(data["events"], 1):
            if not isinstance(expected, dict) or not isinstance(expected.get("aim"), str):
                raise ValueError(f"bad event at dart {i}")
            actual = leg.throw(expected["aim"])
            if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
                raise ValueError(f"replay mismatch at dart {i}")
        return leg


def describe(event):
    return (f"Visit {event['visit']} / dart {event['dart']}   {event['before']} left"
            f"   {event['aim']} -> {event['hit']}   {event['result']}   | {event['after']} left")


def scoreboard(leg):
    st = leg.state
    if status(st) == "WON":
        return f"CHECKOUT WON | {leg.score} closed in {len(leg.events)} darts."
    if status(st) == "LOST":
        return f"DRILL ENDED | {st.left} left after {leg.limit} visits."
    return (f"REMAINING {st.left}   | Visit {leg.limit - st.visits + 1}/{leg.limit}"
            f"   | {st.darts} darts in hand   | Bust returns to {st.start}")


def advice(leg, aim=None):
    if aim is not None and aim not in AIMS:
        raise ValueError("unknown aim")
    ranked = leg.coach.rank(leg.state)
    printed = ranked[:3] if aim is None else [v for v in ranked if v[0] == aim]
    print("Chance to finish by the last visit, adapting after every hit:")
    for a, p in printed:
        print(f"  {a:>3}  {p:8.3%}")
    ideal = route(leg.state.left, leg.state.darts)
    print("Perfect-hit route this visit:", " ".join(ideal) if ideal else "unavailable")
    if ranked[0][1] == 0:
        print("All aims have zero checkout chance within this horizon.")
    if aim is not None:
        weights = leg.model.rows[aim]
        n = sum(w for _, w in weights)
        print("Landing distribution:", " / ".join(f"{hit} {w / n:.1%}" for hit, w in weights))


def compare(leg):
    s = leg.state
    best, adaptive = leg.coach.rank(s)[0]
    fixed = chart_aim(s)
    baseline = chart_chance(leg.model, s)
    print("Same throw profile and deadline. Both policies adjust after each landing.")
    print("Policy                 First aim   Finish by limit   Win now   Bust now")
    for label, aim, chance in [("Adaptive probability", best, adaptive),
                               ("Perfect-route chart", fixed, baseline)]:
        win, bust = readout(leg.model, aim, s)
        print(f"{label:22} {aim:>5}   {chance:14.3%}   {win:7.2%}   {bust:8.2%}")
    print(f"Checkout difference: {100 * (adaptive - baseline):+.3f} percentage points.")


def prompt(leg, autosave):
    print(f"DOUBLE-OUT / Checkout notebook   | {leg.model.config['name']}   | seed {leg.seed}")
    print("Choose a bed: S1..20, D1..20, T1..20, SB (25), DB (50).")
    print("Commands: hint, odds AIM, compare, history, save PATH, help, quit.")
    print("Finish on a double or DB. Overscore, leave 1 or reach 0 any other way: visit void.")
    print(scoreboard(leg))
    while status(leg.state) == "PLAYING":
        try:
            line = input("aim> ").strip()
        except EOFError:
            print()
            break
        if not line:
            continue
        command, _, arg = line.partition(" ")
        command, arg = command.upper(), arg.strip()
        try:
            if command == "QUIT" and not arg:
                break
            if command == "HELP" and not arg:
                print("Enter just the target, e.g. D16. A miss still uses a dart.")
                print("hint ranks first aims. odds D16 shows landing chances. save PATH resumes later.")
            elif command == "HINT" and not arg:
                advice(leg)
            elif command == "ODDS":
                advice(leg, arg.upper())
            elif command == "COMPARE" and not arg:
                compare(leg)
            elif command == "HISTORY" and not arg:
                print("\n".join(map(describe, leg.events)) or "No darts thrown.")
            elif command == "SAVE" and arg:
                leg.save(arg)
                print(f"Saved {arg}")
            elif not arg and command in AIMS:
                print(describe(leg.throw(command)))
                if autosave:
                    leg.save(autosave)
            else:
                print("Unknown input. Try D16, hint, odds D16, compare, save PATH, history, help or quit.")
                continue
            print(scoreboard(leg))
        except (OSError, ValueError) as error:
            print(f"Input or save error: {error}")
    if status(leg.state) == "PLAYING":
        if autosave:
            leg.save(autosave)
            print(f"Paused. Resume with: python3 darts.py resume {autosave}")
        else:
            print("Session closed. Use save PATH before quitting to keep a position.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode")
    for name in ("play", "advise", "compare"):
        p = sub.add_parser(name)
        p.add_argument("--score", type=int, default=45)
        p.add_argument("--visits", type=int, default=2)
        p.add_argument("--seed", type=int)
        p.add_argument("--profile", default="club", help="club, perfect, or JSON profile file")
        if name == "play":
            p.add_argument("--save", metavar="FILE", help="autosave every dart; also saves a finished game")
        elif name == "advise":
            p.add_argument("--aim", help="examine one aim including its landing distribution")
    train = sub.add_parser("profile", help="convert a two-column practice CSV to a portable profile")
    train.add_argument("csv")
    train.add_argument("output", help="new JSON file")
    train.add_argument("--name", default="practice log")
    sub.add_parser("resume").add_argument("file")
    sub.add_parser("replay").add_argument("file")
    if argv is None:
        argv = sys.argv[1:]
    args = parser.parse_args(argv or ["play"])
    if args.mode == "profile":
        model = read_training(args.csv, args.name)
        data = json.dumps(model.config, indent=2, ensure_ascii=False) + "\n"
        with open(args.output, "x", encoding="utf8") as output:
            output.write(data)
        counts = model.config["overrides"]
        n = sum(sum(row.values()) for row in counts.values())
        print(f"Recorded {n} throws across {len(counts)} aims. "
              f"The other {len(AIMS) - len(counts)} aims use the synthetic club profile.")
        print("Observed rows use raw frequencies; inspect sample sizes before interpreting odds.")
        return
    if args.mode in ("resume", "replay"):
        leg = Leg.load(args.file)
        if args.mode == "replay":
            print(f"Replay verified | {leg.model.config['name']} | seed {leg.seed}")
            for e in leg.events:
                print(describe(e))
            print(scoreboard(leg))
        else:
            prompt(leg, args.file)
        return
    cfg = {"base": args.profile} if args.profile in ("club", "perfect") else read(args.profile)
    leg = Leg(args.score, args.visits, secrets.randbits(63) if args.seed is None else args.seed, Model(cfg))
    if args.mode == "compare":
        print(scoreboard(leg))
        compare(leg)
    elif args.mode == "advise":
        print(scoreboard(leg))
        advice(leg, args.aim.upper() if args.aim else None)
    else:
        prompt(leg, args.save)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as err:
        sys.exit(f"darts: {err}")
    except KeyboardInterrupt:
        sys.exit("\nSession interrupted.")
