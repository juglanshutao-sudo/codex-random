"""Write a variation score: add the missing wake hole or change every speed by a factor."""
import argparse
import json
from pathlib import Path

from siren import read_score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--restore-wake", action="store_true", help="补回原作尾流环 180 度孔")
    parser.add_argument("--speed-factor", type=float, default=1.0, help="将转速乘以此数")
    args = parser.parse_args()
    try:
        s = read_score(args.score)
        if args.out.resolve() == args.score.resolve() or args.out.exists():
            raise ValueError("请选择新的输出曲谱文件名")
        if not 0 < args.speed_factor <= 4:
            raise ValueError("转速倍数必须大于 0，且不超过 4")
        if args.restore_wake:
            wake = next((r for r in s["rings"] if r["id"] == "wake"), None)
            if wake is None or any(min(abs(a-180),360-abs(a-180)) < wake["hole_width"] for a in wake["degrees"]):
                raise ValueError("180° 处已有通孔，或谱中缺少 wake 孔圈")
            wake["degrees"] = sorted(wake["degrees"]+[180])
        for node in s["speed"]:
            node[1] *= args.speed_factor
            if node[1] > 100:
                raise ValueError("变速后超出每秒 100 转的输入范围")
        with args.out.open("x", encoding="utf-8") as out:
            json.dump(s,out,ensure_ascii=False,indent=2)
            out.write("\n")
    except (OSError, ValueError, KeyError, TypeError) as err:
        parser.exit(2,f"变奏失败：{err}\n")
    print(args.out)


if __name__ == "__main__":
    main()
