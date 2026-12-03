"""复现三份 V1 评审的见证；所有断言和导出的值来自当前求解器。"""
import argparse
from fractions import Fraction as F
from pathlib import Path

from ledger import CASES, Pool, lattice, run
from study import write_json


def reproduce():
    paper = Pool((9,18),(1,4),(3,1))
    blocked = Pool((6,6),(1,1),(1,2))
    semantics = {mode:run(blocked, trace=True, admission=mode, explain_stop=True)["policies"]["dominant"]
                 for mode in ("stop","skip")}
    stop, skip = semantics["stop"], semantics["skip"]
    assert stop["counts"] == [3,1] and stop["termination"]["ready_and_fit"] == "A"
    assert stop["termination"]["blocked_tenant"] == "B" and stop["remaining"] == [2,1]
    assert skip["counts"] == [4,1] and skip["sorted"][0] == stop["sorted"][0]
    match = {mode:run(paper, "BA", admission=mode)["policies"]["dominant"]["counts"]
             for mode in ("stop","skip")}
    assert match == {"stop":[3,2],"skip":[3,2]}
    rect = run(Pool((6,12),(1,1),(1,3)))["policies"]
    assert rect["dominant"]["sorted"] == [F(1,2),F(2,3)]
    assert rect["fair"]["sorted"] == [F(1,2),F(3,4)] and rect["fair"]["optima"] == [(3,3)]
    grains = {}
    for k in (6,7,8,12,16,24):
        p = Pool(*CASES["coarse"],split=k)
        grains[k] = p.describe(lattice(p)["fair"][0])
    drops = {"6_to_7": grains[6]["sorted"][0]-grains[7]["sorted"][0],
             "8_to_12": grains[8]["sorted"][0]-grains[12]["sorted"][0]}
    assert drops == {"6_to_7":F(2,273), "8_to_12":F(1,156)}
    embeds=[]
    for old,new in [(6,12),(8,16),(8,24)]:
        scaled = [n*(new//old) for n in grains[old]["counts"]]
        q = Pool(*CASES["coarse"],split=new)
        actual = q.describe(scaled)
        assert min(actual["remaining"])>=0 and actual["sorted"] == grains[old]["sorted"]
        assert grains[new]["sorted"] >= actual["sorted"]
        assert actual["equiv"] == grains[old]["equiv"]
        embeds.append(dict(old=old,new=new,embedded_counts=scaled,equivalent_work=actual["equiv"],
                           preserved_shares=actual["sorted"]))
    return dict(blocked=semantics, paper_9x18=match, rectangle={"online":rect["dominant"],"offline":rect["fair"]},
                coarse=grains,min_share_decreases=drops,embeddings=embeds)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("evidence/v2/review-cases.json"))
    args = p.parse_args()
    result = reproduce()
    write_json(args.out,result)
    print("stop/skip", {k:v["counts"] for k,v in result["blocked"].items()})
    print("6→7、8→12 的最低份额降幅", *(str(x) for x in result["min_share_decreases"].values()))
    print("整倍嵌入", len(result["embeddings"]), "组")
