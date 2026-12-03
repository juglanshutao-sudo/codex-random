"""Review regressions: compensated wrong coefficients and every small directed move."""
from unittest.mock import patch

import rook
from experiment import audit, permutation_boards, require, unpack


def coefficient_regression():
    original = rook.rook_numbers

    def faulty(rows):
        values = original(rows)
        values[2] += 1
        values[3] += 2
        return values

    perms = permutation_boards(4)
    require(audit(14433, 4, perms)["legal"] == 4, "regression fixture")
    with patch.object(rook, "rook_numbers", faulty):
        require(rook.analyze(unpack(14433, 4))["legal"] == 4, "fault must cancel in total")
        try:
            audit(14433, 4, perms)
        except AssertionError as error:
            require("rook coefficient k=2" in str(error), f"unexpected error: {error}")
            print(f"Detected compensated coefficient fault: {error}")
        else:
            raise AssertionError("coefficient fault escaped")


def check(n, before, released, barred, placements):
    after = before ^ released ^ barred
    result = rook.move_effect(unpack(before, n), unpack(after, n))
    common = before & after
    admissible = [p for p in placements if not p & common]
    pre = {p for p in placements if not p & before}
    post = {p for p in placements if not p & after}
    expected = dict(background_legal=len(admissible), gained=len(post-pre), lost=len(pre-post),
                    using_released=sum(bool(p & released) for p in admissible),
                    using_newly_forbidden=sum(bool(p & barred) for p in admissible),
                    using_both=sum(bool(p & released and p & barred) for p in admissible),
                    delta=len(post)-len(pre))
    for key, value in expected.items():
        require(result[key] == value, f"{n=} {before=} {released=} {barred=} {key=}")
    return result


def main():
    coefficient_regression()
    count = 0
    overlaps = 0
    for n in (1,2,3):
        placements = permutation_boards(n)
        for before in range(1 << (n*n)):
            for i in range(n*n):
                for j in range(n*n):
                    released, barred = 1 << i, 1 << j
                    if before & released and not before & barred:
                        result = check(n, before, released, barred, placements)
                        count += 1
                        overlaps += int(result["using_both"] > 0)
    print(f"n≤3: checked {count} directed single-ban moves; {overlaps} with nonempty joint usage")
    before = sum(1 << i for i in (0,1,2,4,7,11))
    released, barred = 1 << 7, 1 << 13
    result = check(4, before, released, barred, permutation_boards(4))
    reverse = check(4, before^released^barred, barred, released, permutation_boards(4))
    require(result["delta"] == -1 and reverse["delta"] == 1, "4×4 reversal")
    print("4×4 six bans: forward and reverse verified by explicit schedule differences")


if __name__ == "__main__":
    main()
