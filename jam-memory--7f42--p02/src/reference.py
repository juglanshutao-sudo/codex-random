"""Small synchronous reference integrator with explicit per-car draws."""


def step(positions, speeds, length, vmax, moving_p, stopped_p, draws):
    next_speeds = []
    for index, current in enumerate(speeds):
        ahead = positions[(index + 1) % len(positions)]
        distance = (ahead - positions[index]) % length or length
        speed = min(current + 1, vmax, distance - 1)
        probability = stopped_p if current == 0 else moving_p
        next_speeds.append(max(0, speed - (draws[index] < probability)))
    return [(x + v) % length for x, v in zip(positions, next_speeds)], next_speeds


def smoke():
    pos, vel = [0, 2, 5], [0, 1, 2]
    expected = [([1, 4, 7], [1, 2, 2]), ([3, 6, 0], [2, 2, 1])]
    for index, answer in enumerate(expected):
        result = step(pos, vel, 8, 5, 0, 0, [0.6] * 3)
        assert result == answer, (index, result, answer)
        pos, vel = result
        print(f"step={index+1} positions={pos} speeds={vel}")
    for length in (8, 16, 32):
        for n in range(1, length + 1):
            pos, vel = list(range(n)), [0] * n
            for _ in range(length * 4):
                pos, vel = step(pos, vel, length, 5, 0, 0, [0.5] * n)
                assert len(set(pos)) == n
            assert sum(vel) == min(n * 5, length - n)
    print("56 deterministic rings reached exact stationary triangular flow")


if __name__ == "__main__":
    smoke()
