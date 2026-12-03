"""Small, independently inspectable probes preceding the grid experiment."""
import json
import math


def principal(a):
    return (a + math.pi) % math.tau - math.pi


def lift_chain(values):
    wrapped = list(map(principal, values))
    est = [wrapped[0]]
    for a, b in zip(wrapped, wrapped[1:]):
        est.append(est[-1] + principal(b-a))
    return est


def main():
    values = [0.4+0.9*i for i in range(13)]
    clean_error = max(abs(a-b) for a,b in zip(lift_chain(values),values))
    # 2x2 cycle: one directed closed path sums to exactly one turn.
    ring = [0, 1.5, 3, -1.5]
    circulation = sum(principal(b-a) for a,b in zip(ring,ring[1:]+ring[:1]))
    # Isolated components donate independent invisible whole-turn shifts.
    shifted = [0.2,1.1, 0.6+2*math.tau,1.4+2*math.tau]
    unshifted = [0.2,1.1,0.6,1.4]
    shift_error = max(abs(principal(a)-principal(b)) for a,b in zip(shifted,unshifted))
    assert clean_error < 1e-12 and shift_error < 1e-12
    assert abs(circulation - math.tau) < 1e-12
    print(json.dumps(dict(clean_max_rad=clean_error, directed_cycle_turns=circulation/math.tau,
                          invisible_component_shift_max_rad=shift_error),indent=2))


if __name__ == '__main__':
    main()
