"""Tag Orbit -- finite experiments on cyclic tag systems."""
def step(program, state):
    phase, word = state
    if not word:
        raise ValueError("empty queue has no successor")
    append = program[phase] if word[0] == "1" else ""
    return (phase + 1) % len(program), word[1:] + append


from collections import deque
from schema import inputs


def run(machine, max_steps, max_cells):
    """Brent's power-of-two checkpoints store one full queue beside the live one."""
    inputs(machine, max_steps, max_cells)
    program = machine["program"]
    queue = deque(machine["initial"])
    phase = time = anchor_time = anchor_phase = 0
    anchor = queue.copy()
    interval = 1
    repeat_from = None
    while True:
        if not queue:
            outcome = "halt"
            break
        distance = time - anchor_time
        if distance and phase == anchor_phase and len(queue) == len(anchor) and queue == anchor:
            outcome, repeat_from = "repeat", anchor_time
            break
        if time == max_steps:
            outcome = "step_limit"
            break
        append = program[phase] if queue[0] == "1" else ""
        if len(queue) - 1 + len(append) > max_cells:
            outcome = "cell_limit"
            break
        if distance == interval:
            anchor, anchor_phase, anchor_time = queue.copy(), phase, time
            interval *= 2
        queue.popleft()
        queue.extend(append)
        phase = (phase + 1) % len(program)
        time += 1
    return {"format": "tag-orbit/1", "machine": machine,
            "limits": {"steps": max_steps, "cells": max_cells},
            "outcome": outcome, "steps": time, "repeat_from": repeat_from,
            "final": [phase, "".join(queue)]}
