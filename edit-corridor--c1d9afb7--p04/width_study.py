"""Independent coordinate enumeration for review finding P04-R1."""
import json

from corridor import band, full


def geometry(m, n, k):
    if m - n > k:
        return 0, 0
    widths = [sum(abs(i-j) <= k for j in range(n+1)) for i in range(m+1)]
    cells = sum(abs(i-j) <= k for i in range(1, m+1) for j in range(1, n+1))
    peak = max(left + right for left, right in zip(widths, widths[1:]))
    return cells, peak


def run():
    widths = []
    errors = []
    for m, n in [(1,1), (2,2), (3,3), (32,32), (35,32), (17,1)]:
        a, near, far = "a"*m, "a"*n, "b"*n
        full_cells = m*n
        full_slots = 2*(n+1)
        for k in range(m+2):
            close, distant = band(a, near, k), band(a, far, k)
            cells, slots = geometry(m, n, k)
            row = dict(m=m, n=n, k=k, cells=cells, slots=slots,
                       near=close.distance, far=distant.distance)
            widths.append(row)
            for target, measured in ((near, close), (far, distant)):
                oracle = full(a, target).distance
                expected = oracle if oracle <= k else None
                if (measured.distance, measured.cells, measured.peak_slots) != (expected, cells, slots):
                    errors.append([row, "oracle", target])
            if (cells == full_cells) != (k >= m-1):
                errors.append([row, "all-cells boundary"])
            first_full_slots = max(m-n, (n+2)//2)
            if (slots == full_slots) != (k >= first_full_slots):
                errors.append([row, "all-slots boundary"])
    return {"study": "P04-R1-width", "widths": widths, "errors": errors, "pass": not errors}


if __name__ == "__main__":
    result = run()
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result["pass"] else 1)
