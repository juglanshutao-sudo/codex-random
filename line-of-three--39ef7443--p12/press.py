"""Compile a validated JSON specification, or independently query an existing plate."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from artwork import make_card, make_plate
from lettering import KeyNumbers, exact
from model import Edition, Layout, SpecError
from reread import Plate


def write_csv(dest, head, rows):
    with dest.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(head)
        writer.writerows(rows)


def segment_report(ruler, delta, target):
    """Exact one-sided worst visible displacement on each interval of C ticks.

    For affine, log and reciprocal scales the magnitude of the inverse slope
    is monotone on a valid branch. The extremum of a fixed physical shift
    therefore occurs at an endpoint or at a clipping transition.
    """
    y0, y1 = ruler.ys[0], ruler.ys[-1]
    for (p,a),(q,b) in zip(ruler.by_y,ruler.by_y[1:]):
        worst=0
        for y in {p,q,max(p,min(q,y0+delta)),max(p,min(q,y1-delta))}:
            v = ruler.value(y)
            for shift in (-delta,delta):
                v2=ruler.value(max(y0,min(y1,y+shift)))
                worst=max(worst,abs(v-v2))
        midpoint_value=ruler.value((p+q)/2)
        rounding=max(abs(midpoint_value-a),abs(midpoint_value-b))
        yield [min(a,b),max(a,b),q-p,worst,worst>target,
               p-delta<y0-1e-8 or q+delta>y1+1e-8,rounding]


def proof_note(e,layout,segments,reads,numbers):
    """Group adjacent physical tick intervals that fail the specified target."""
    unit=e.axes["C"].unit
    runs=[]
    for lo,hi,_,worst,over,*_ in sorted(segments):
        if not over:
            continue
        if runs and runs[-1][1]==lo:
            runs[-1][1]=hi
            runs[-1][2]=max(worst,runs[-1][2])
        else:
            runs.append([lo,hi,worst])
    baseline=next(p for p in layout.candidates if p[0]==.5)
    chosen=next(p for p in layout.candidates if p[0]==layout.t)
    lines=[f"# {e.title} · 读数校样","",
           f"纸幅 {e.width:g} × {e.height:g} mm。中尺位于两外尺间距的 {layout.t:.0%}。"
           f"两端沿轴落尺公差分别为 ±{e.errors[0]:g}、±{e.errors[1]:g} mm。","",
           f"在所枚举的轴位中，选中版的最大变换项误差为 {chosen[2]:.6g}，居中版为 {baseline[2]:.6g}。","",
           f"## 超过 ±{e.target:g} {unit} 的连续读数尺段",""]
    if runs:
        lines+=["| C 值域 | 最大可见偏移 |","|---|---:|"]
        lines += [f"| {exact(lo)}–{exact(hi)} {unit} | {worst:.4g} {unit} |" for lo,hi,worst in runs]
    else:
        lines+=["各段可见偏移均在目标以内。"]
    lines+=["","端部偏出尺外的部分另见 segments.csv 的 may_run_off_paper。"
            "若只报最近一条刻线，单次取整误差见 nearest_tick_rounding_abs。","",
            "## 校准题","",
            "| A | B | 中心读数 | 可见范围 | 状态 |","|---:|---:|---:|---|---|"]
    state={"edge":"越过端部","inside":"在尺内","outside":"中心越界"}
    for row in reads:
        v=row["read"]
        bounds=row["on_scale_interval"]
        visible=f"{numbers.output(bounds[0],'lower')}–{numbers.output(bounds[1],'upper')}" if bounds else "无刻度"
        answer=numbers.output(v) if v is not None else "—"
        lines.append(f"| {exact(row['a'])} | {exact(row['b'])} | {answer} | {visible} | {state[row['status']]} |")
    lines+=["","数值来自重新读取导出 SVG 的几何坐标。实物打印后，请用直尺量取 100 mm 标定线，再用题卡记录实际读数。"]
    return "\n".join(lines)+"\n"


def compile_edition(spec, out):
    e=Edition.load(json.loads(Path(spec).read_text(encoding="utf-8")))
    layout=Layout(e)
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        d=Path(tmp)
        marks=make_plate(layout,d/"plate.svg")
        plate=Plate(d/"plate.svg")
        reads=[plate.read(*pair) for pair in e.checks]
        numbers=KeyNumbers(e.target,plate.rulers["C"])
        make_card(layout,reads,d/"practice.svg",numbers)
        delta=(1-layout.t)*e.errors[0]+layout.t*e.errors[1]
        segments=list(segment_report(plate.rulers["C"],delta,e.target))
        write_csv(d/"segments.csv",["c_min","c_max","tick_spacing_mm","worst_visible_abs_shift",
                                   "exceeds_target","may_run_off_paper","nearest_tick_rounding_abs"],segments)
        (d/"proof.md").write_text(proof_note(e,layout,segments,reads,numbers),encoding="utf-8")
        write_csv(d/"layouts.csv",["middle_fraction","mm_per_term","term_error"],layout.candidates)
        report=dict(title=e.title,paper_mm=[e.width,e.height],middle_fraction=layout.t,
                    projected_contact_mm=delta,target_abs=e.target,printed_marks={k:len(v) for k,v in marks.items()},
                    segments_over_target=sum(row[4] for row in segments),checks=reads)
        (d/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        for item in d.iterdir():
            os.replace(item,out/item.name)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="command",required=True)
    p=commands.add_parser("build",help="generate plate, calibration card, interval and layout reports")
    p.add_argument("spec",type=Path)
    p.add_argument("out",type=Path)
    p=commands.add_parser("read",help="read an intersection on the serialized SVG")
    p.add_argument("plate",type=Path)
    p.add_argument("a",type=float)
    p.add_argument("b",type=float)
    p=commands.add_parser("budget",help="certify placement tolerances over a continuous output range")
    p.add_argument("plate",type=Path)
    p.add_argument("low",type=float)
    p.add_argument("high",type=float)
    p.add_argument("target",type=float,help="required absolute output accuracy")
    p.add_argument("out",type=Path,help="folder for budget.svg and budget.json")
    args=parser.parse_args()
    try:
        if args.command=="read":
            if not math.isfinite(args.a) or not math.isfinite(args.b):
                raise SpecError("contacts must be finite")
            result=Plate(args.plate).read(args.a,args.b)
        elif args.command=="budget":
            from budget import issue
            result=issue(args.plate,args.low,args.high,args.target,args.out)
        else:
            result=compile_edition(args.spec,args.out)
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    except (OSError,ValueError,ArithmeticError) as err:
        print(f"press: {err}",file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
