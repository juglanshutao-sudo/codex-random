"""Independent oracle: enumerate beat subsets; retain inclusion-minimal Latin trades."""
import itertools
import json
import re
from verify import START, VARIANT, run


def enumerate_edits(grid, notes, loop):
    def travel(square):
        total = 0
        for row in square:
            for j in range(len(row) if loop else len(row) - 1):
                total += abs(notes[row[j]] - notes[row[(j + 1) % len(row)]])
        return total

    n = len(grid)
    found = {}
    for a, b in itertools.combinations(range(n), 2):
        accepted = []
        for length in range(1, n):
            for subset in itertools.combinations(range(n), length):
                if any(prior.issubset(subset) for prior in accepted):
                    continue
                variant = [row[:] for row in grid]
                for j in subset:
                    variant[a][j], variant[b][j] = variant[b][j], variant[a][j]
                if any(set(row) != set(notes) for row in variant):
                    continue
                accepted.append(set(subset))
                found[a+1, b+1, grid[a][subset[0]], tuple(j+1 for j in subset)] = travel(variant)
    return travel(grid), found


def main():
    checked = 0
    for source in (START, VARIANT):
        score = json.loads(source.read_text())
        grid = [row[:] for row in score["matrix"]]
        for move in score["moves"]:
            a, b = [v-1 for v in move["voices"]]
            for col in move["beats"]:
                j = col-1
                grid[a][j], grid[b][j] = grid[b][j], grid[a][j]
        for loop in (False, True):
            original, expected = enumerate_edits(grid, score["palette"], loop)
            for goal in ("smooth", "angular"):
                flags = ["--loop"] if loop else []
                lines = run("suggest", source, "--top", 1000, "--goal", goal, *flags).splitlines()
                assert f"{original} semitones total" in lines[0]
                got, costs = {}, []
                for row in lines[1:]:
                    m = re.fullmatch(r"\s*(\d+) \(([+-]\d+)\)  trade (\d+) (\d+) (\w+)   beats ([\d,]+)", row)
                    assert m, row
                    cost, delta, a, b = map(int, m.groups()[:4])
                    assert cost == original + delta
                    got[a, b, m[5], tuple(map(int, m[6].split(",")))] = cost
                    costs.append(cost)
                assert got == expected and len(got) == len(costs)
                assert sorted(costs, reverse=goal == "angular") == costs
                checked += len(costs)
    assert "No proper orbit" in run("suggest", START, "--pair", 1, 2)
    print(f"All {checked} ranked options match minimal valid column subsets and independent pitch-interval sums.")
    print("Base and edited scores × open and looped phrases × smooth and angular ordering; whole-cycle case checked.")


if __name__ == "__main__":
    main()
