"""Read a single published coupon through the same measurement path as a CSV row."""
from pathlib import Path
import json
from fold import coupon_row


def main():
    src=json.loads((Path(__file__).resolve().parent/"examples/ganesh-published.json").read_text())
    row={k:str(src[k]) for k in ("unit","material","t","r","A","B","blank")}
    row.update(id="Published-1",angle=str(src["turn"]),angle_kind="turn",exclude="",review="",
               tool="未披露",grain="未披露",face="未披露")
    def calculate(changes):
        sample,group=coupon_row(dict(row,**changes),{})
        assert group is None
        return sample
    s=calculate({})
    expected=src["published"]
    assert abs(s["bd"]-expected["BD"])<1e-9 and abs(s["ba"]-expected["BA"])<1e-9
    assert round(s["k"],2)==expected["K_rounded"]
    delta_a=calculate({"A":str(src["A"]+.05)})["k"]-s["k"]
    delta_r=calculate({"r":str(src["r"]+.10)})["k"]-s["k"]
    print("来源",src["source"],src["url"],sep="\n")
    print(f"独立公开单例：A={src['A']:.2f}, B={src['B']:.2f}, blank={src['blank']:.2f}, r={src['r']:.2f}, t={src['t']:.2f} mm, turn={src['turn']}°")
    print(f"本工具 BD {s['bd']:.5f} mm；BA {s['ba']:.5f} mm；K {s['k']:.7f}，按源文精度 {s['k']:.2f}。")
    print(f"单因素数值扰动：仅 A 增加 0.05 mm → ΔK {delta_a:+.7f}；仅内半径增加 0.10 mm → ΔK {delta_r:+.7f}。")
    print("仅有一组公开数值，未提供量具标准不确定度、逐次原始测量或重复件散布；此例不生成生产工况锁。")

if __name__=="__main__":
    main()
