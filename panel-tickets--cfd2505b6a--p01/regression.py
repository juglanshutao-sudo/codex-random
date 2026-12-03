"""Regression cases supplied by the independent reviews, plus exact tie-breaks."""
from copy import deepcopy
import json
from experiments import load_case
from panel import audit, metrics, feasible
from verify import verify


def check_rejected(case, original, change):
    row = deepcopy(original)
    change(row)
    try:
        verify(case, row)
    except ValueError:
        return
    raise RuntimeError(f"错误证书被接受：{change}")


def main():
    case = load_case("crossing")
    row = audit(case, 2)
    print(verify(case,row))
    empty = load_case("impossible")
    impossible = audit(empty, 2)
    print(verify(empty,impossible))
    invalid = [lambda r:r.update(swaps=-7), lambda r:r.update(maximin_books=99999),
               lambda r:r.update(repaired=r["rounded"]), lambda r:r["optimal"].update(score=99),
               lambda r:r["uniform"].update(denominator=2), lambda r:r["optimal"]["counts"].update(A=True),
               lambda r:r.update(rounded=r["optimal"]), lambda r:r.update(title="另一名册")]
    for change in invalid:
        check_rejected(case,row,change)
    for change in (lambda r:r.update(budget=0), lambda r:r.update(optimal={"minimum":"1"}),
                   lambda r:r.update(budget=0,optimal={"minimum":"1"})):
        check_rejected(empty,impossible,change)
    ids,panels=feasible(case)
    # B=3: same primary optimum and second-moment score, later lexical book.
    check_rejected(case,audit(case,3),lambda r:r.update(optimal=metrics(ids,panels,[0,2,1])))
    # With a structurally excluded person the minimum is zero for all books.
    excluded=load_case("excluded")
    ids,panels=feasible(excluded)
    check_rejected(excluded,audit(excluded,2),lambda r:r.update(optimal=metrics(ids,panels,[2,0])))
    # Long ordered strings but few multisets: use the second exact replay path.
    print(verify(case,audit(case,12)))
    continuous_bad = [lambda r:r["continuous"].update(upper="0"),
                      lambda r:r["continuous"].update(loss_lower="1/3"),
                      lambda r:r["continuous"].update(lottery=["1","1","0"]),
                      lambda r:r["continuous"].update(lottery=["1","0","0"]),
                      lambda r:r["continuous"]["person_weights"].update(A="1/0"),
                      lambda r:r["continuous"].update(person_weights={k:"1/3" for k in "ABCD"}),
                      lambda r:r["continuous"].update(status="interval"),
                      lambda r:r.pop("continuous"), lambda r:r.update(schema_version=4)]
    for change in continuous_bad:
        check_rejected(case,row,change)
    large = load_case("large")
    interval = audit(large,1)
    if interval["continuous"]["status"] != "interval":
        raise RuntimeError("区间对照没有产生开放区间")
    print(verify(large,interval))
    check_rejected(large,interval,lambda r:r["continuous"].update(status="exact"))
    print(json.dumps({"tampered_rejected":len(invalid)+len(continuous_bad)+6,"valid_checked":4}))


if __name__ == "__main__":
    main()
