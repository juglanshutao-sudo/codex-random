"""固定枚举、边界搜证及错误成本的原始观测。输出 JSON，可用 diff 对照。"""
from itertools import product
import json
from pathlib import Path
from kernel import prove, replay
from search import Search
from syntax import LedgerError, Parser, term

ROOT = Path(__file__).resolve().parent


def left_tensor(items):
    node = term("var", items[0])
    for name in items[1:]:
        node = term("pair", node, term("var", name))
    return node


def run():
    rows = []
    for count in range(1, 5):
        names = [f"t{i}" for i in range(count)]
        stock = " ".join(f"linear {name}: T;" for name in names)
        p = Parser(stock + " goal " + "*".join(["T"] * count) + ";").problem()
        for assignment in product(names, repeat=count):
            expected = len(set(assignment)) == count
            try:
                replay(p, prove(p, left_tensor(assignment)))
                accepted = True
            except LedgerError:
                accepted = False
            assert expected == accepted
            rows.append({"stock": count, "assignment": assignment,
                         "type_only": True, "oracle_exactly_once": expected, "kernel": accepted})

    searches = []
    for example, depth, work in [
        ("production", 2, 18000), ("production", 7, 4), ("production", 7, 18000),
        ("counter", 7, 18000), ("refuted", 0, 1), ("unknown", 2, 200)
    ]:
        p = Parser((ROOT / "examples" / f"{example}.once").read_text()).problem()
        search = Search(p, depth, work)
        status, value = search.run()
        if status == "PROVED":
            replay(p, prove(p, value))
        if status == "REFUTED":
            replay(p, value)
        searches.append({"example": example, "depth": depth, "work": work, "visits": search.visits,
                         "splits": search.splits, "status": status,
                         "reason": value if status == "UNKNOWN" else "certificate replayed"})
    return {"assignments": rows, "searches": searches}


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
