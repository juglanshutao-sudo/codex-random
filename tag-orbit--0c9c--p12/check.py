"""Independent certificate replay using bytes and a moving head. No simulator import."""
import argparse
import sys
from schema import fields, inputs, integer, load, word


def verify(cert):
    fields(cert, ["format", "machine", "limits", "outcome", "steps", "repeat_from", "final"])
    if cert["format"] != "tag-orbit/1":
        raise ValueError("unsupported certificate format")
    limits = cert["limits"]
    fields(limits, ["steps", "cells"])
    machine = cert["machine"]
    inputs(machine, limits["steps"], limits["cells"])
    n = cert["steps"]
    integer(n, 0, limits["steps"], "executed steps")
    final = cert["final"]
    program = [s.encode() for s in machine["program"]]
    if type(final) is not list or len(final) != 2:
        raise ValueError("invalid final configuration")
    integer(final[0], 0, len(program)-1, "final phase")
    word(final[1], "final queue")
    witness = cert["repeat_from"]
    if witness is not None:
        integer(witness, 0, n-1, "repeat witness")
    tape = bytearray(machine["initial"].encode())
    head = 0
    anchor = bytes(tape)
    anchor_at = 0
    for t in range(n + 1):
        phase = t % len(program)
        size = len(tape) - head
        reason = None
        back = None
        if size == 0:
            reason = "halt"
        elif t > anchor_at and (t-anchor_at) % len(program) == 0 and size == len(anchor):
            if memoryview(tape)[head:] == anchor:
                reason, back = "repeat", anchor_at
        if reason is None:
            append = program[phase] if tape[head] == 49 else b""
            if t == limits["steps"]:
                reason = "step_limit"
            elif size-1+len(append) > limits["cells"]:
                reason = "cell_limit"
        if reason:
            if (t != n or cert["outcome"] != reason or witness != back
                    or final != [phase, tape[head:].decode()]):
                raise ValueError(f"certificate disagrees with replay at step {t} ({reason})")
            return True
        if t == n:
            raise ValueError("no stopping condition at claimed endpoint")
        if t & (t + 1) == 0:
            anchor, anchor_at = bytes(tape[head:]), t
        head += 1
        tape.extend(append)
        if head >= 4096 and head * 2 >= len(tape):
            del tape[:head]
            head = 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate")
    args = parser.parse_args()
    try:
        data = load(args.certificate)
        verify(data)
        print(f'Verified {data["outcome"]} at step {data["steps"]}.')
    except (OSError, ValueError) as exc:
        print(f"Invalid: {exc}", file=sys.stderr)
        sys.exit(2)
