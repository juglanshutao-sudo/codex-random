"""Inspect a merge schedule and independently verify its exact small-instance frontier."""
import argparse
import csv
import hashlib
import heapq
import json
import re
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

from exact import EXACT_LIMIT, frontier, kraft_bound

DEFAULT_REPLAY_BYTES = 64 * 1024 * 1024
DEFAULT_REPLAY_RUNS = 1024


def valid_input(weights, fanin):
    if not isinstance(weights, (list, tuple)) or not weights:
        raise ValueError("at least one run is required")
    if any(type(w) is not int or w < 0 for w in weights):
        raise ValueError("run lengths must be non-negative integer bytes")
    if type(fanin) is not int or fanin < 2:
        raise ValueError("fan-in must be an integer >= 2")


def replay(weights, fanin, steps):
    """Validate node lineage and compute work and height from the operations."""
    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    active = {i: (w, 0) for i, w in enumerate(weights)}
    written = 0
    for out, group in enumerate(steps, len(weights)):
        if not isinstance(group, list) or not 2 <= len(group) <= fanin:
            raise ValueError("illegal merge width")
        if any(type(i) is not int or i not in active for i in group) or len(set(group)) != len(group):
            raise ValueError("merge references a repeated or unavailable run")
        children = [active.pop(i) for i in group]
        size = sum(child[0] for child in children)
        written += size
        active[out] = (size, max(child[1] for child in children) + 1)
    if len(active) != 1:
        raise ValueError("plan does not end with exactly one run")
    total, depth = next(iter(active.values()))
    return {"written": written, "depth": depth, "operations": len(steps), "steps": steps,
            "write_amplification": written / total if total else None}


def schedule(weights, fanin, policy):
    n = len(weights)
    steps = []
    if policy == "sequential":
        active = list(range(n))
        while len(active) > 1:
            following = []
            for start in range(0, len(active), fanin):
                group = active[start:start + fanin]
                if len(group) == 1:
                    following.extend(group)
                else:
                    following.append(n + len(steps))
                    steps.append(group)
            active = following
    elif policy == "shortest":
        heap = [(w, i) for i, w in enumerate(weights)]
        heapq.heapify(heap)
        width = 2 + (n - 2) % (fanin - 1)
        while len(heap) > 1:
            group = [heapq.heappop(heap) for _ in range(width)]
            out = n + len(steps)
            steps.append([i for _, i in group])
            heapq.heappush(heap, (sum(w for w, _ in group), out))
            width = fanin
    else:
        raise ValueError("unknown policy")
    return replay(weights, fanin, steps)


def pareto_points(rows):
    if rows is None:
        return None
    points = []
    for row in rows:
        cost = row["minimum_written"]
        if cost is not None and (not points or cost < points[-1][1]):
            points.append([row["budget"], cost])
    return points


def analyze(weights, fanin):
    valid_input(weights, fanin)
    rows = frontier(weights, fanin) if len(weights) <= EXACT_LIMIT else None
    return {
        "schema": 1, "weights": list(weights), "fanin": fanin,
        "exact_limit": EXACT_LIMIT, "input_bytes": sum(weights),
        "sequential": schedule(weights, fanin, "sequential"),
        "shortest": schedule(weights, fanin, "shortest"),
        "frontier": rows, "pareto": pareto_points(rows),
    }


def same_json(actual, expected):
    """JSON booleans and whole-valued floats are distinct from integer counts."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(same_json(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(same_json(a, b) for a, b in zip(actual, expected))
    return actual == expected


def check_disk_receipt(result):
    disk = result["disk"]
    if not isinstance(disk, dict) or set(disk) != {"expected_sha256", "sequential", "shortest"}:
        raise ValueError("invalid disk receipt fields")
    digest = disk["expected_sha256"]
    if not isinstance(digest, str) or re.fullmatch("[0-9a-f]{64}", digest) is None:
        raise ValueError("invalid expected SHA-256")
    for name in ("sequential", "shortest"):
        sizes = list(result["weights"])
        step_bytes = []
        for group in result[name]["steps"]:
            amount = sum(sizes[i] for i in group)
            step_bytes.append(amount)
            sizes.append(amount)
        expected = {"written": sum(step_bytes), "final_bytes": sizes[-1],
                    "sha256": digest, "step_bytes": step_bytes}
        if not same_json(disk[name], expected):
            raise ValueError(f"{name} disk receipt disagrees with planned bytes or common digest")


def verify(result):
    try:
        _verify_plan(result)
        if "disk" in result:
            check_disk_receipt(result)
    except (KeyError, TypeError, IndexError, AttributeError) as error:
        raise ValueError(f"malformed certificate: {error}") from None
    return True


def _verify_plan(result):
    """Check certificates without running the subset DP."""
    if not isinstance(result, dict) or not same_json(result.get("schema"), 1):
        raise ValueError("unrecognized document")
    weights, fanin = result["weights"], result["fanin"]
    valid_input(weights, fanin)
    if not same_json(result["input_bytes"], sum(weights)) or not same_json(result["exact_limit"], EXACT_LIMIT):
        raise ValueError("input metadata mismatch")
    for name in ["sequential", "shortest"]:
        plan = result[name]
        if not same_json(replay(weights, fanin, plan["steps"]), plan) or schedule(weights, fanin, name) != plan:
            raise ValueError("policy plan mismatch")
    rows = result["frontier"]
    if not same_json(result["pareto"], pareto_points(rows)):
        raise ValueError("Pareto points disagree with budget table")
    if len(weights) > EXACT_LIMIT:
        if rows is not None:
            raise ValueError("unexpected exact frontier")
        return True
    if not isinstance(rows, list) or len(rows) != len(weights):
        raise ValueError("incomplete frontier")
    for h, row in enumerate(rows):
        bound = kraft_bound(weights, fanin, h)
        if not same_json(row["budget"], h) or not same_json(row["minimum_written"], bound):
            raise ValueError("claimed optimum contradicts Kraft bound")
        if bound is None:
            if row["steps"] != []:
                raise ValueError("infeasible budget has a witness")
        else:
            witness = replay(weights, fanin, row["steps"])
            if witness["depth"] > h or witness["written"] != bound:
                raise ValueError("witness fails to attain claimed optimum")
    if result["shortest"]["written"] != rows[-1]["minimum_written"]:
        raise ValueError("unrestricted shortest plan is suboptimal")
    return True


def byte_stream(handle):
    while block := handle.read(65536):
        yield from block


def write_histogram(consumer, counts):
    for value, count in enumerate(counts):
        while count:
            size = min(count, 65536)
            consumer(bytes([value]) * size)
            count -= size


def disk_verify(result, max_bytes=DEFAULT_REPLAY_BYTES, max_runs=DEFAULT_REPLAY_RUNS):
    """Materialize the two registered policies on the same sorted inputs."""
    verify(result)
    plans = {name: result[name] for name in ("sequential", "shortest")}
    return materialize(result["weights"], plans, max_bytes, max_runs)


def replay_witness(result, budget, max_bytes=DEFAULT_REPLAY_BYTES, max_runs=DEFAULT_REPLAY_RUNS):
    """Run the certified budget-specific tree and measure every merged file."""
    verify(result)
    rows = result["frontier"]
    if rows is None:
        raise ValueError(f"exact witnesses support at most {EXACT_LIMIT} runs")
    if type(budget) is not int or not 0 <= budget < len(rows):
        raise ValueError(f"budget must be an integer between 0 and {len(rows)-1}")
    row = rows[budget]
    if row["minimum_written"] is None:
        raise ValueError(f"no feasible witness for depth budget {budget}")
    plan = replay(result["weights"], result["fanin"], row["steps"])
    observed = materialize(result["weights"], {"witness": plan}, max_bytes, max_runs)
    return {"budget": budget, "depth": plan["depth"], "minimum_written": row["minimum_written"],
            "steps": plan["steps"], **observed}


def materialize(weights, plans, max_bytes, max_runs):
    """Bound aggregate payload writes before creating the first input file."""
    if type(max_bytes) is not int or max_bytes < 0 or type(max_runs) is not int or max_runs < 1:
        raise ValueError("replay limits require non-negative bytes and positive run count")
    required = sum(weights) + sum(plan["written"] for plan in plans.values())
    if required > max_bytes:
        raise ValueError(f"replay needs {required} bytes of writes, limit is {max_bytes}")
    if len(weights) > max_runs:
        raise ValueError(f"replay needs {len(weights)} input runs, limit is {max_runs}")
    with TemporaryDirectory(prefix="merge-atlas-") as temp:
        root = Path(temp)
        expected = [0] * 256
        originals = []
        for i, weight in enumerate(weights):
            copies, rem = divmod(weight, 256)
            counts = [copies + int((value - 37 * i) % 256 < rem) for value in range(256)]
            path = root / f"in-{i}"
            with path.open("wb") as handle:
                write_histogram(handle.write, counts)
            expected = [a + b for a, b in zip(expected, counts)]
            originals.append(path)
        digest = hashlib.sha256()
        write_histogram(digest.update, expected)
        receipts = {"expected_sha256": digest.hexdigest()}
        for name, plan in plans.items():
            paths = dict(enumerate(originals))
            lengths = []
            for out, children in enumerate(plan["steps"], len(originals)):
                path = root / f"{name}-{out}"
                with ExitStack() as stack:
                    readers = [byte_stream(stack.enter_context(paths[i].open("rb"))) for i in children]
                    handle = stack.enter_context(path.open("wb"))
                    block = bytearray()
                    for value in heapq.merge(*readers):
                        block.append(value)
                        if len(block) == 65536:
                            handle.write(block)
                            block.clear()
                    handle.write(block)
                observed_size = path.stat().st_size
                if observed_size != sum(paths[i].stat().st_size for i in children):
                    raise ValueError("materialized step does not preserve its input bytes")
                lengths.append(observed_size)
                for i in children:
                    used = paths.pop(i)
                    if i >= len(originals):
                        used.unlink()
                paths[out] = path
            final = next(iter(paths.values()))
            with final.open("rb") as handle:
                actual = hashlib.file_digest(handle, "sha256").hexdigest()
            if actual != digest.hexdigest() or sum(lengths) != plan["written"]:
                raise ValueError("disk output disagrees with the model or sorted multiset")
            receipts[name] = {"written": sum(lengths), "final_bytes": final.stat().st_size,
                              "sha256": actual, "step_bytes": lengths}
            if final not in originals:
                final.unlink()
        return receipts


def corpus():
    with (Path(__file__).parent / "data" / "canterbury.csv").open() as handle:
        return [int(row["bytes"]) for row in csv.DictReader(handle)]


def read_certificate(path):
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"duplicate JSON key: {key}")
            obj[key] = value
        return obj

    def invalid_number(value):
        raise ValueError(f"invalid JSON number: {value}")

    return json.loads(path.read_text(), object_pairs_hook=pairs, parse_constant=invalid_number)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="compare schedules and emit JSON")
    plan.add_argument("--fanin", type=int, required=True)
    plan.add_argument("--disk", action="store_true", help="materialize sorted byte streams in a temporary directory")
    plan.add_argument("--canterbury", action="store_true", help="use the 11 published file sizes")
    plan.add_argument("weights", type=int, nargs="*", metavar="BYTES")
    check = commands.add_parser("verify", help="replay JSON plans and check bounded optima")
    check.add_argument("certificate", type=Path)
    check.add_argument("--replay-disk", action="store_true", help="regenerate files and compare the attached receipt")
    witness = commands.add_parser("replay-witness", help="materialize a depth-constrained optimum")
    witness.add_argument("certificate", type=Path)
    witness.add_argument("--budget", type=int, required=True)
    for command in (plan, check, witness):
        command.add_argument("--max-replay-bytes", type=int, default=DEFAULT_REPLAY_BYTES,
                             help="limit initial plus merged payload writes (default 64 MiB)")
        command.add_argument("--max-replay-runs", type=int, default=DEFAULT_REPLAY_RUNS,
                             help="limit input files for physical replay (default 1024)")
    args = parser.parse_args()
    limits = {"max_bytes": args.max_replay_bytes, "max_runs": args.max_replay_runs}
    try:
        if args.command == "verify":
            result = read_certificate(args.certificate)
            verify(result)
            if args.replay_disk:
                if "disk" not in result:
                    raise ValueError("physical replay requires an attached disk receipt")
                observed = disk_verify(result, **limits)
                if not same_json(observed, result["disk"]):
                    raise ValueError("attached disk receipt differs from fresh physical replay")
            print(json.dumps({"verified": True, "plan_verified": True,
                              "budgets_checked": len(result["frontier"] or []),
                              "disk_receipt": "consistent" if "disk" in result else "absent",
                              "physical_replay": args.replay_disk}))
        elif args.command == "replay-witness":
            result = read_certificate(args.certificate)
            print(json.dumps(replay_witness(result, args.budget, **limits), indent=2))
        else:
            if args.canterbury and args.weights:
                raise ValueError("choose positional sizes or --canterbury")
            result = analyze(corpus() if args.canterbury else args.weights, args.fanin)
            if args.disk:
                result["disk"] = disk_verify(result, **limits)
            print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
