"""落笔路书 · 从同一份原始笔画生成和校验走笔路线。"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
from xml.etree.ElementTree import ParseError

from planner import measure, solve
from proof import write_proof
from routebook import load_source, verified, write_bundle


def replay(job, report, route, selected, points):
    if selected is not None and not 1 <= selected <= len(route):
        raise ValueError(f"--step must be in 1..{len(route)}")
    for n, ((i, rev), step) in enumerate(zip(route, report["steps"]), 1):
        if selected is not None and selected != n:
            continue
        stroke = job.strokes[i]
        print(f"{n:04} {step['layer']} / {stroke.id}  "
              f"{'锁向' if stroke.locked else '反向' if rev else '正向'}")
        print(f"     抬笔 {step['travel_from']} → {step['entry']}  {step['pen_up_mm']:.3f} mm")
        print(f"     落笔 {step['entry']} → {step['exit']}  {step['points']} 点 / {step['ink_mm']:.3f} mm")
        if points:
            print("     " + " → ".join(f"({x:g}, {y:g})" for x,y in (reversed(stroke.points) if rev else stroke.points)))
    if report["parking"] and (selected is None or selected == len(route)):
        park = report["parking"]
        print(f"停车 {park['from']} → {park['to']}  {park['pen_up_mm']:.3f} mm")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    plan = commands.add_parser("plan", help="生成 plot.svg 和 route.json")
    plan.add_argument("--mode", choices=["auto", "exact", "quick"], default="auto")
    audit = commands.add_parser("audit", help="重开输出，逐笔与源文件核对")
    audit.add_argument("--optimality", action="store_true", help="再求精确解并报告所存路线的最优性差距")
    play = commands.add_parser("replay", help="依绘图次序回放抬笔和落笔运动")
    play.add_argument("--step", type=int, help="只看指定笔（从 1 起）")
    play.add_argument("--points", action="store_true", help="打印落笔的全部采样点")
    proof = commands.add_parser("proof", help="导出原顺序和已排顺序的空走对照 PNG（可选 Pillow）")
    for cmd in (plan, audit, play, proof):
        cmd.add_argument("source", type=Path, help="原始毫米笔画 JSON")
        cmd.add_argument("bundle", type=Path, help="plan 需要新的输出目录，其他命令读取该目录")
    proof.add_argument("image", type=Path, help="新 PNG 文件")
    args = parser.parse_args(argv)
    job, digest = load_source(args.source)
    if args.action == "plan":
        if os.path.lexists(args.bundle):
            raise ValueError("output already exists; choose a new directory")
        route, method = solve(job, args.mode)
        # Stage and read back both files before exposing the directory to callers.
        stage = Path(tempfile.mkdtemp(prefix=".plot-route-", dir=args.bundle.parent))
        try:
            write_bundle(stage, job, route, method, digest)
            report, _ = verified(stage, job, digest)
            stage.rename(args.bundle)
        finally:
            if stage.exists():
                shutil.rmtree(stage)
    else:
        report, route = verified(args.bundle, job, digest)
    if args.action == "audit" and (args.optimality or report["solver"] == "exact"):
        exact_route, _ = solve(job, "exact")
        gap = report["optimized_mm"] - measure(job, exact_route)
        if report["solver"] == "exact" and abs(gap) > 1e-8:
            raise ValueError(f"exact label contradicted by recomputation: gap {gap:.8f} mm")
        print(f"精确复算 · 与最优空走距离相差 {gap:.6f} mm")
    if args.action == "proof":
        write_proof(job, route, report, args.image)
        print(f"对照图已保存至 {args.image}")
    elif args.action == "replay":
        replay(job, report, route, args.step, args.points)
    else:
        print(f"{'已导出' if args.action == 'plan' else '核验通过'} · {job.title} · "
              f"{len(route)} 笔 / {len(job.layers)} 层 / {report['solver']}")
        print(f"空走 {report['baseline_mm']:.3f} → {report['optimized_mm']:.3f} mm"
              f"  节省 {report['saved_mm']:.3f} mm  墨线 {report['ink_mm']:.3f} mm")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ParseError, RecursionError) as exc:
        print(f"落笔路书：{exc}", file=sys.stderr)
        sys.exit(2)
