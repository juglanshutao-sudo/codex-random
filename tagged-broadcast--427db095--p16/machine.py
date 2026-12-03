"""Integer register-register reservation station teaching model."""
from dataclasses import dataclass, asdict
import re


REG = r"R(?:[0-9]|1[0-5])"
ASM = re.compile(rf"(ADD|SUB|MUL)\s+({REG})\s*,\s*({REG})\s*,\s*({REG})")
INIT = re.compile(rf"\.INIT\s+({REG})\s+([+-]?[0-9]+)")


def parse(source):
    program = []
    regs = {f"R{i}": 0 for i in range(16)}
    declared = set()
    for line_no, raw in enumerate(source.splitlines(), 1):
        line = raw.partition("#")[0].strip().upper()
        if not line:
            continue
        if match := ASM.fullmatch(line):
            program.append(match.groups())
        elif match := INIT.fullmatch(line):
            reg, literal = match.groups()
            if program or reg in declared:
                raise ValueError(f"line {line_no}: misplaced or duplicate .init")
            value = int(literal)
            if not -(2**31) <= value < 2**31:
                raise ValueError(f"line {line_no}: initial value outside int32 range")
            regs[reg] = value
            declared.add(reg)
        else:
            raise ValueError(f"line {line_no}: invalid instruction: {raw.strip()}")
    return program, regs


@dataclass(frozen=True)
class Config:
    add: int = 1
    mul: int = 6
    buses: int = 1
    stations: int = 3  # per execution unit

    def __post_init__(self):
        if any(type(x) is not int or x < 1 for x in asdict(self).values()):
            raise ValueError("latencies, buses and station counts must be positive integers")


@dataclass
class Entry:
    tag: str
    op: str
    dst: str
    args: list  # int for a captured value, str for a producer tag
    pool: str
    state: str = "waiting"
    remaining: int = 0
    result: int | None = None


def calculate(op, a, b):
    if op == "ADD":
        value = a + b
    elif op == "SUB":
        value = a - b
    else:
        value = a * b
    return ((value + 0x80000000) & 0xffffffff) - 0x80000000


def simulate(program, initial, config):
    regs = dict(initial)
    owners = {}
    active = []  # kept in issue order, also the arbitration priority
    times = {}
    trace = []
    next_pc = 0
    broadcasts = {}
    while next_pc < len(program) or active:
        clock = len(trace) + 1
        pending = [e for e in active if e.state == "completed"]
        starts = []
        # Selection uses the previous cycle's ready bits. New wakes start next cycle.
        for pool in ("add", "mul"):
            members = [e for e in active if e.pool == pool]
            if any(e.state == "running" for e in members):
                continue
            for e in members:
                if e.state == "waiting" and all(isinstance(a, int) for a in e.args):
                    starts.append(e)
                    break

        bus = []
        for winner in pending[:config.buses]:
            tag, result = winner.tag, winner.result
            broadcasts[tag] = result
            times[tag]["write"] = clock
            write = owners.get(winner.dst) == tag
            if write:
                regs[winner.dst] = result
                del owners[winner.dst]
            woke = []
            for reader in active:
                for operand, value in enumerate(reader.args):
                    if value == tag:
                        reader.args[operand] = result
                        woke.append(f"{reader.tag}.{'AB'[operand]}")
            bus.append(dict(tag=tag, value=result, dst=winner.dst, wrote=write, woke=woke))
            active.remove(winner)

        for e in starts:
            e.state = "running"
            e.remaining = getattr(config, e.pool)
            times[e.tag]["start"] = clock
        finished = []
        for e in active:
            if e.state == "running":
                e.remaining -= 1
                if e.remaining == 0:
                    e.result = calculate(e.op, *e.args)
                    e.state = "completed"
                    times[e.tag]["finish"] = clock
                    finished.append(e.tag)

        issued, stall = None, None
        if next_pc < len(program):
            op, dst, a, b = program[next_pc]
            pool = "mul" if op == "MUL" else "add"
            if sum(e.pool == pool for e in active) < config.stations:
                issued = f"I{next_pc + 1}"
                args = [owners.get(reg, regs[reg]) for reg in (a, b)]
                active.append(Entry(issued, op, dst, args, pool))
                owners[dst] = issued
                times[issued] = {"issue": clock}
                next_pc += 1
            else:
                stall = f"I{next_pc+1}: {pool} stations full"

        trace.append(dict(cycle=clock, eligible=[e.tag for e in pending], bus=bus,
                          start=[e.tag for e in starts], finish=finished, issue=issued,
                          stall=stall, stations=[asdict(e) for e in active],
                          owners=owners.copy(), regs=regs.copy()))
    return dict(config=asdict(config), instructions=program, initial=initial,
                cycles=len(trace), final=regs, results=broadcasts, timing=times, trace=trace)
