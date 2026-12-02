"""Run with python draw.py --help for examples."""
import argparse
import json
from string import ascii_uppercase

from mechanism import cycle_certificate, eating, envy, exchange, parse, random_priority, validate


def strings(matrix):
    return [[str(x) for x in row] for row in matrix]


def analyze(rows):
    profile = parse(rows)
    seats = ascii_uppercase[:len(rows)]
    ps, timeline = eating(profile)
    rsd = random_priority(profile)
    out = {"profile": rows, "seats": seats}
    for name, shares in (("PS", ps), ("RSD", rsd)):
        validate(shares)
        cycle = cycle_certificate(profile, shares)
        item = {"matrix": strings(shares), "violations": [
            {"agent": i+1, "compared_with": j+1, "top_k": k, "deficit": str(d)}
            for i, j, k, d in envy(profile, shares)], "trade": None}
        if cycle:
            delta, result, gains = exchange(profile, shares, cycle)
            item["trade"] = {
                "amount": str(delta),
                "edges": [[i+1, seats[s], seats[t]] for i, s, t in cycle],
                "after": strings(result), "cutoff_gains": strings(gains)}
        out[name] = item
    out["events"] = [{"from": str(start), "to": str(end), "choices": "".join(seats[x] for x in choices),
                      "exhausted": "".join(seats[x] for x in depleted)}
                     for start, end, choices, depleted in timeline]
    return out


def display(out):
    print("抽签之前   /   " + "  ".join(out["profile"]))
    print("每行是一人的中签概率，每列对应一个席位。")
    for name in ("RSD", "PS"):
        info = out[name]
        print(f"\n{name:>4}   " + "".join(f"{s:>8}" for s in out["seats"]))
        for i, row in enumerate(info["matrix"], start=1):
            print(f"{i:>4}   " + "".join(f"{x:>8}" for x in row))
        violations = info["violations"]
        if violations:
            v = violations[0]
            print(f"无嫉妒条件失效：{v['agent']} 号按自己的前 {v['top_k']} 志愿合计，"
                  f"比拿 {v['compared_with']} 号的份额少 {v['deficit']}。")
        else:
            print("所有人按自己的每一个志愿阈值比较，均达到无嫉妒条件。")
        trade = info["trade"]
        if trade:
            print(f"开奖前可交换 {trade['amount']} 份概率：")
            for i, s, t in trade["edges"]:
                print(f"  {i} 号让出 {s}，换取更喜欢的 {t}。")
            print("交换后各人前 1 至前 N 志愿的累计概率增量：")
            for i, row in enumerate(trade["cutoff_gains"], start=1):
                print(f"  {i} 号  " + "  ".join(row))
        else:
            print("偏好交易图无环，此矩阵满足序数效率。")
    print("\nPS 进食时间线（按人的顺序列出当前选择）")
    for event in out["events"]:
        print(f"  {event['from']:>4} → {event['to']:<4}  {event['choices']}   耗尽 {event['exhausted']}")


def main():
    parser = argparse.ArgumentParser(description="输入每人的完整偏好，例如 python draw.py ABCD ABCD BACD BACD")
    parser.add_argument("rankings", nargs="*", help="2 至 7 人，每人一串从最喜欢到最不喜欢的席位字母")
    parser.add_argument("--json", action="store_true", help="导出精确矩阵、耗尽时刻、交换后的矩阵和各阈值的收益")
    args = parser.parse_args()
    try:
        result = analyze(args.rankings or ["ABCD","ABCD","BACD","BACD"])
    except ValueError as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        display(result)


if __name__ == "__main__":
    main()
