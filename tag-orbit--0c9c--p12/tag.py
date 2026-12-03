"""Explore a cyclic tag machine or export a replayable certificate."""
from collections import deque
from itertools import islice
import argparse
import json
import sys
from orbit import run
from schema import load


def preview(s):
    if len(s) > 64:
        return s[:32] + "…" + s[-16:] + f" ({len(s)} bits)"
    return s or "ε"


class Cursor:
    def __init__(self, certificate):
        self.certificate = certificate
        self.machine = certificate["machine"]
        self.end = certificate["steps"]
        self.time = 0
        self.queue = deque(self.machine["initial"])
        self.program = self.machine["program"]
        # Each visited transition needs only its consumed bit for inversion.
        self.head_bits = bytearray((self.end + 7) // 8)

    def go(self, target):
        if not 0 <= target <= self.end:
            raise ValueError(f"outside 0..{self.end}")
        while self.time < target:
            head = self.queue.popleft()
            if head == "1":
                self.queue.extend(self.program[self.time % len(self.program)])
                self.head_bits[self.time // 8] |= 1 << (self.time % 8)
            self.time += 1
        while self.time > target:
            self.time -= 1
            bit = self.head_bits[self.time // 8] & (1 << (self.time % 8))
            if bit:
                rule = self.program[self.time % len(self.program)]
                for _ in range(len(rule)):
                    self.queue.pop()
            self.queue.appendleft("1" if bit else "0")

    def bits(self, start, count):
        if start < 0 or not 1 <= count <= 256:
            raise ValueError("use a nonnegative bit offset and a count from 1 to 256")
        size = len(self.queue)
        if start >= size:
            return ""
        end = min(start + count, size)
        if start <= size - end:
            return "".join(islice(self.queue, start, end))
        return "".join(islice(reversed(self.queue), size - end, size - start))[::-1]

    def window(self, start, count):
        return f"queue[{start}:{start+count}] = {self.bits(start, count) or 'ε'}  (length {len(self.queue)})"

    def row(self):
        pc = self.time % len(self.program)
        data = self.queue
        size = len(data)
        shown = self.bits(0, 64) or "ε"
        if size > 64:
            shown = self.bits(0, 32) + "…" + self.bits(size-16, 16) + f" ({size} bits)"
        label = f"t={self.time}  pc={pc}  queue={shown}"
        if self.time == self.end:
            limits = self.certificate["limits"]
            outcome = self.certificate["outcome"]
            if outcome == "halt":
                reason = "halt: empty queue"
            elif outcome == "repeat":
                reason = f'repeat: same state as t={self.certificate["repeat_from"]}'
            elif outcome == "step_limit":
                reason = f'step_limit: {self.time}/{limits["steps"]} steps used; unknown'
            else:
                added = len(self.machine["program"][pc]) if data[0] == "1" else 0
                needed = len(data) - 1 + added
                reason = f'cell_limit: next queue needs {needed} bits, cap {limits["cells"]}; unknown'
            return label + f"  [{reason}]"
        rule = self.machine["program"][pc]
        append = rule if data[0] == "1" else ""
        return label + f"  | head={data[0]}  rule={preview(rule)}  append={preview(append)}"


def walk(cursor):
    print("Commands: next (Enter), back, go STEP, bits OFFSET COUNT, quit")
    print(cursor.row())
    for command in sys.stdin:
        args = command.strip().split()
        try:
            if args == ["quit"]:
                break
            if not args or args == ["next"]:
                cursor.go(cursor.time + 1)
            elif args == ["back"]:
                cursor.go(cursor.time - 1)
            elif len(args) == 2 and args[0] == "go":
                cursor.go(int(args[1]))
            elif len(args) == 3 and args[0] == "bits":
                print(cursor.window(int(args[1]), int(args[2])))
                continue
            else:
                raise ValueError("use next, back, go STEP, bits OFFSET COUNT, or quit")
            print(cursor.row())
        except ValueError as exc:
            print(f"Cannot move: {exc}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for mode in ("run", "trace", "walk"):
        sub = modes.add_parser(mode)
        sub.add_argument("machine", help="JSON file with initial and program")
        sub.add_argument("--steps", type=int, default=4096)
        sub.add_argument("--cells", type=int, default=8192)
        if mode == "trace":
            sub.add_argument("--start", type=int, default=0)
            sub.add_argument("--count", type=int, default=20)
            sub.add_argument("--bits", type=int, nargs=2, metavar=("OFFSET", "COUNT"))
    args = parser.parse_args()
    cert = run(load(args.machine), args.steps, args.cells)
    if args.mode == "run":
        print(json.dumps(cert, indent=2))
        return
    cursor = Cursor(cert)
    print(f'{cert["outcome"]} at step {cert["steps"]}', end="")
    if cert["outcome"] == "repeat":
        print(f' = step {cert["repeat_from"]}', end="")
    print()
    if args.mode == "walk":
        walk(cursor)
        return
    if args.count < 1:
        raise ValueError("--count must be positive")
    cursor.go(args.start)
    for t in range(args.start, min(cursor.end+1, args.start+args.count)):
        cursor.go(t)
        print(cursor.row())
        if args.bits:
            print("    " + cursor.window(*args.bits))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
