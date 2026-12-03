#!/usr/bin/env python3
"""行星合齿 · 理想简单直齿行星排装配条件核对"""
import argparse
import json
from pathlib import Path
from planet import parse, evaluate, candidates


def display(x):
    mark = lambda ok:"通过" if ok else "未通过"
    print(f"行星合齿  {x['sun']} / {x['planet']} / {x['ring']} 齿 · 模数 {x['module_mm']} mm")
    print(f"综合 {mark(x['pass_all'])}   同轴 {mark(x['coaxial'])}   相位 {mark(x['phase'])}   齿顶净距 {mark(x['clear'])}")
    ring_mm = x["ring_mesh_radius_mm"]
    ring_label = (f"{ring_mm:.6g} mm" if ring_mm is not None else
                  f"无可实现中心距（R≤P，节圆半径代数差 {x['ring_pitch_difference_mm']:+.6g} mm）")
    print(f"太阳侧中心距 {x['carrier_radius_mm']:.6g} mm，内齿圈侧 {ring_label}，行星齿顶直径 {x['planet_tip_diameter_mm']:.6g} mm")
    print("孔号   角位/圈      太阳侧余数   内齿圈侧余数/齿")
    for h in x["holes"]:
        print(f"{h['id']:>3}    {h['turn']:<10}   {h['sun_residue']:<10}   {h['ring_residue']}")
    for q in x["pairs"]:
        print(f"孔 {q['i']}–{q['j']}   轴距 {q['axis_mm']:.8g}   净距 {q['tip_gap_mm']:+.8g} mm   {q['state']}")
    if x["worst"]:
        q = x["worst"]
        print(f"最小净距 {q['tip_gap_mm']:+.8g} mm（孔 {q['i']}–{q['j']}）")
    else:
        print("单孔无行星对，净距条件自然满足。")
    if "replacement" in x:
        alt = x["replacement"]
        print(f"重排孔 {alt['hole']} · {alt['note']} · {len(alt['choices'])} 个可行格点")
        for c in alt["choices"]:
            print(f"  {c['turn']:>9} 圈    转动 {c['delta']:>9} 圈    与固定孔最小净距 {c['moving_tip_gap_mm']:+.6g} mm")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input",type=Path,help="UTF-8 JSON 方案")
    cli.add_argument("--svg",type=Path,help="写入装配图")
    cli.add_argument("--json",type=Path,help="写入完整数值证据")
    cli.add_argument("--replace",type=int,metavar="孔号",help="枚举该孔的可行位置，保留其余孔")
    a = cli.parse_args()
    try:
        paths = [p.resolve() for p in (a.input,a.svg,a.json) if p]
        if len(set(paths)) != len(paths):
            raise ValueError("输入、SVG、JSON 须使用不同路径")
        v = parse(json.loads(a.input.read_text(encoding="utf-8")))
        x = evaluate(*v)
        if a.replace is not None:
            choices,note = candidates(*v,a.replace)
            x["replacement"] = dict(hole=a.replace,note=note,choices=choices)
        if a.svg:
            from drawing import svg
            a.svg.write_text(svg(x),encoding="utf-8")
        if a.json:
            a.json.write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        display(x)
    except (ValueError,OSError) as exc:
        cli.exit(2,f"输入或输出错误：{exc}\n")


if __name__ == "__main__":
    main()
