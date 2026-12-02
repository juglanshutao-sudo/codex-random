"""Independent chart certificate and played-route checker (Python 3, Node for chart data)."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

# Axial q,r displacements. The UI uses odd-row offset neighbors instead.
DELTAS = dict(E=(1, 0), SE=(0, 1), SW=(-1, 1), W=(-1, 0),
              NW=(0, -1), NE=(1, -1), WAIT=(0, 0))


def axial(offset):
    x, y = offset
    return x - y // 2, y


def charts():
    root = Path(__file__).resolve().parent
    raw = subprocess.check_output(["node", "-p", "JSON.stringify(require('./levels.js'))"], cwd=root)
    return {chart["id"]: chart for chart in json.loads(raw)}


class Checker:
    def __init__(self, chart):
        self.period = chart["period"]
        self.terrain = {axial((x, y)): set(chart["flood"].get(symbol, []))
                        for y, row in enumerate(chart["map"]) for x, symbol in enumerate(row)
                        if symbol != " "}
        self.stops = [(axial(p["from"]), axial(p["to"])) for p in chart["mail"]]
        # 0 = at post office, 1 = on board, 2 = delivered. No bit masks.
        self.start = (axial(chart["start"]), 0, (0,) * len(self.stops))

    @staticmethod
    def complete(state):
        return all(parcel == 2 for parcel in state[2])

    def move(self, state, action):
        pos, tide, parcels = state
        if self.complete(state) or not isinstance(action, str) or action not in DELTAS:
            return None
        dx, dy = DELTAS[action]
        dest = (pos[0] + dx, pos[1] + dy)
        phase = (tide + 1) % self.period
        if dest not in self.terrain or phase in self.terrain[dest]:
            return None
        updated = tuple(1 if n == 0 and dest == pickup else
                        2 if n == 1 and dest == drop else n
                        for n, (pickup, drop) in zip(parcels, self.stops))
        return dest, phase, updated

    def follow(self, actions):
        if not isinstance(actions, list):
            raise ValueError("expected a list of moves")
        state = self.start
        for number, action in enumerate(actions, 1):
            state = self.move(state, action)
            if state is None:
                raise ValueError(f"illegal action at turn {number}")
        return state

    def layers(self):
        current = {self.start}
        visited = set(current)
        counts = []
        while current:
            if any(self.complete(state) for state in current):
                return counts
            counts.append(len(current))
            following = set()
            for state in current:
                for action in DELTAS:
                    destination = self.move(state, action)
                    if destination is not None and destination not in visited:
                        following.add(destination)
            visited.update(following)
            current = following
        raise ValueError("goal unreachable")


def integer_number(value):
    # JavaScript and JSON accept 7 and 7.0 as the same numeric value.
    return type(value) is int or (type(value) is float and value.is_integer())


def verify(packet, campaign):
    if not isinstance(packet, dict) or packet.get("format") != "hex-courier/1":
        raise ValueError("unknown route format")
    chart = packet.get("chart")
    if not isinstance(chart, str) or chart not in campaign:
        raise ValueError("unknown chart")
    checker = Checker(campaign[chart])
    final = checker.follow(packet.get("actions"))
    proof = packet.get("certificate")
    if not isinstance(proof, dict):
        raise ValueError("missing certificate")
    winning = checker.follow(proof.get("witness"))
    if not checker.complete(winning):
        raise ValueError("witness misses a delivery")
    counts = checker.layers()
    minimum = len(counts)
    supplied = proof.get("exhaustedLayers")
    if (not integer_number(proof.get("minimum")) or proof["minimum"] != minimum
            or len(proof["witness"]) != minimum
            or not isinstance(supplied, list) or any(not integer_number(x) for x in supplied)
            or supplied != counts):
        raise ValueError("shortest-distance certificate mismatch")
    return {"chart": chart, "playedTurns": len(packet["actions"]), "delivered": checker.complete(final),
            "minimum": minimum, "exhaustedBeforeGoal": sum(counts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route", type=Path, nargs="+")
    args = parser.parse_args()
    campaign = charts()
    for path in args.route:
        try:
            if path.stat().st_size > 1_000_000:
                raise ValueError("route exceeds 1 MB")
            result = verify(json.loads(path.read_bytes()), campaign)
            print(json.dumps(result))
        except (OSError, ValueError) as exc:
            print(f"{path.name}: {exc}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
