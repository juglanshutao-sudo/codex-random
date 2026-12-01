"""V0: exercise a single inertial gate's pending edge at its deadline."""
import heapq


def pulse(width, delay, inertial):
    # Each pair shares a timestamp when the falling input meets a due output.
    queue = [(10, "input", 1, 0), (10 + width, "input", 0, 0)]
    heapq.heapify(queue)
    generation = 0
    output = 0
    result = []
    while queue:
        time = queue[0][0]
        batch = []
        while queue and queue[0][0] == time:
            batch.append(heapq.heappop(queue))
        for _, kind, value, ticket in batch:
            if kind == "due" and (not inertial or generation == ticket):
                output = value
                result.append((time, output))
        for _, kind, value, _ in batch:
            if kind == "input":
                generation += 1
                if not inertial or value != output:
                    heapq.heappush(queue, (time + delay, "due", value, generation))
    return result


if __name__ == "__main__":
    for width in (2, 3, 4):
        for inertial in (False, True):
            observed = pulse(width, 3, inertial)
            expected = [] if inertial and width < 3 else [(13, 1), (13 + width, 0)]
            print(f"width={width} delay=3 inertial={inertial} events={observed}")
            assert observed == expected
