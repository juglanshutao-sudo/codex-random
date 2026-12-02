"""Read-only CLI walkthrough. Run from any directory."""
from pathlib import Path
from roommates import load, main
from oracle import enumerate_stable

here = Path(__file__).resolve().parent
def show(args):
    if main(args) != 0:
        raise SystemExit(2)


if __name__ == "__main__":
    print("① 六人都有人暂留提议。第七步结束时，请沿 A 的第二选择寻找闭环。")
    trace = str(here / "evidence/impossible.trace.json")
    show(["replay", trace, "--step", "7"])
    print("\n② 再走一步。三条边被同时消去。")
    show(["replay", trace])
    truth = enumerate_stable(load(here / "samples/odd-cycles.json"))
    print(f"穷举核对  {truth['examined']} 个完美配对，{len(truth['solutions'])} 个稳定解。")
    print("\n③ 偶环可以稳定。留意同一人的首选怎样移到次选。")
    show(["replay", str(here / "evidence/stable.trace.json")])
