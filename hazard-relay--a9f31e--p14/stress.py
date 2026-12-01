"""Large reconvergent XOR networks with closed-form event times per stage."""
import json
import random
from time import perf_counter

from hazard import parse, simulate


def run(width=127, layers=17, batches=32):
    rng = random.Random(140127)
    nets = [f"in_{n}" for n in range(width)]
    initial = {n: 0 for n in nets}
    delays = [i % 4 for i in range(layers)]
    gates = []
    for layer, delay in enumerate(delays):
        outputs = [f"l{layer}_{n}" for n in range(width)]
        step = 2**layer % width
        for n, out in enumerate(outputs):
            gates.append({"op": "XOR", "in": [nets[n], nets[(n+step) % width]],
                          "out": out, "delay": delay,
                          "mode": "transport" if n % 2 else "inertial"})
        nets = outputs
    stimulus = []
    expected = {0: dict(initial, **{g["out"]: 0 for g in gates})}
    state = dict(expected[0])
    for k in range(1, batches+1):
        # All paths in one layer have identical delays. Separate stimuli enough
        # that the expected value at each wire is its ordinary Boolean value
        # after the accumulated path delay. No scheduler is used in the oracle.
        t = k * (1+sum(delays))
        stage = [rng.getrandbits(1) for _ in range(width)]
        inputs = {n: v for n, v in zip(initial, stage)}
        stimulus.append({"at": t, "set": inputs})
        for layer in range(-1, layers):
            if layer >= 0:
                step = 2**layer % width
                stage = [v ^ stage[(n+step) % width] for n, v in enumerate(stage)]
                t += delays[layer]
            for n, v in enumerate(stage):
                name = f"in_{n}" if layer < 0 else f"l{layer}_{n}"
                if state[name] != v:
                    expected.setdefault(t, {})[name] = v
                    state[name] = v
    rng.shuffle(gates)
    start = perf_counter()
    trace = simulate(parse(dict(inputs=initial, gates=gates, stimulus=stimulus)))
    seconds = perf_counter() - start
    if trace.rows != expected:
        raise AssertionError("a wire's timestamp or value differs from the independent propagation rule")
    return {"seed": 140127, "inputs": width, "gates": len(gates), "layers": layers,
            "input_batches": batches, "visible_edges": sum(len(v) for t, v in expected.items() if t),
            "timestamps_including_initial": len(expected), "all_wire_events_match": True,
            "parse_and_simulate_seconds": round(seconds, 6)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
