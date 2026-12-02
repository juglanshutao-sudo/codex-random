#!/usr/bin/env python3
"""Compile a solo alternating siteswap into a portable practice score."""
import argparse
import csv
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from draw import diagram, focus_diagram
from score import Score, ScoreError, action


def rows_for(score, start, count, first):
    return [score.beat(t, first) for t in range(start, start+count)]


def sheet(score, start, count, first, with_links=False):
    out = [
        f"# 抛接手谱 · {score.word}", "",
        f"{score.balls} 球 · 第 0 拍{first}手 · 第 {start} 至 {start+count-1} 拍", "",
        f"符号每 {score.n} 拍重复，加入左右手后每 {score.hand_period} 拍重复；"
        f"球号与手别一起每 {score.full_period} 拍归位。", "",
        "数字表示到同一球下次出手的拍数。1 递到另一手，2 留在原手，0 让该手空一拍。"
        "负拍指第 0 拍之前。窗口可包含负拍。表中上次动作、下次动作都可能在窗口之外。", "",
        "## 先认球", "",
    ]
    if score.balls:
        for residues, mass, first_id in score.orbits:
            ids = "、".join(chr(ord("A")+i) for i in range(first_id, first_id+mass))
            phases = " → ".join(str(r) for r in residues + residues[:1])
            out.append(f"- {ids} 沿相位 {phases} 循环，走完这条轨道需 {score.n*mass} 拍。")
        ready = {}
        for t in range(start, start+max(score.hs)):
            row = score.beat(t, first)
            if row.prop and row.prop not in ready:
                ready[row.prop] = f"{row.prop} 在第 {t} 拍由{row.hand}手开始"
        out.extend(["", "单独练这一段时，可先把每个球放到它首次动作的手上。"
                    + "，".join(ready.values()) + "。"])
    else:
        out.append("整个循环为空拍，左右手交替数拍。")
    out += ["", "## 逐拍练习", "",
            "| 拍 | 手 | 球 | 数字 | 动作 | 上次动作拍 | 下次动作 |",
            "|---:|:---:|:---:|---:|:---|---:|:---|"]
    for row in rows_for(score, start, count, first):
        previous = "—" if row.previous is None else str(row.previous)
        due = "—" if row.due is None else f"拍 {row.due} · {row.to_hand}手"
        out.append(f"| {row.time} | {row.hand} | {row.prop or '—'} | {row.height} | {action(row.height)} | {previous} | {due} |")
    if with_links:
        out += ["", "[查看各球时间轨迹](paths.svg) · [逐拍 CSV](beats.csv)"]
    return "\n".join(out) + "\n"


def csv_score(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(("beat", "hand", "ball", "value", "action", "previous_beat", "next_beat", "next_hand"))
    for r in rows:
        writer.writerow((r.time, r.hand, r.prop, r.height, action(r.height), r.previous, r.due, r.to_hand))
    return stream.getvalue()


def focus_sheet(score, ball, start, count, first, rows, with_links=False):
    end = start+count-1
    period = score.ball_period(ball)
    anchor = rows[0].due
    out = [f"# 单球跟练 · {score.word} · 球 {ball}", "",
           f"第 {start} 至 {end} 拍，第 0 拍由{first}手开始。负拍指第 0 拍之前。", "",
           f"先看第一行，找到进入窗口的球。沿同一球从出发拍数到接回拍，"
           "每行的接回正好衔接下一行的出发。两端保留窗外动作。", "",
           f"从第 {anchor} 拍{rows[0].to_hand}手接球开始，数 {period} 拍，"
           f"第 {anchor+period} 拍由同一只手在同一谱相位再次接到 {ball}。", "",
           "| 出发拍 | 出手 | 动作 | 接回拍 | 接手 |",
           "|---:|:---:|:---|---:|:---:|"]
    for row in rows:
        depart = str(row.time)+("（窗前）" if row.time < start else "")
        arrive = str(row.due)+("（窗后）" if row.due > end else "")
        out.append(f"| {depart} | {row.hand} | {row.height} · {action(row.height)} | {arrive} | {row.to_hand} |")
    if with_links:
        out += ["", "[单球连续交接图](paths.svg) · [逐段 CSV](beats.csv)"]
    return "\n".join(out)+"\n"


def export(target, score, start, count, first, ball=None):
    if target.exists() or target.is_symlink():
        raise ScoreError(f"导出目录已存在：{target}。请选择新的目录名。")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent, prefix=".flightword-") as temp:
        work = Path(temp) / "practice"
        work.mkdir()
        if ball:
            rows=list(score.focus(ball,start,count,first))
            markdown=focus_sheet(score,ball,start,count,first,rows,True)
            drawing=focus_diagram(score,ball,start,count,first,rows)
        else:
            rows=rows_for(score,start,count,first)
            markdown=sheet(score,start,count,first,True)
            drawing=diagram(score,start,count,first)
        for filename, content in (("score.md",markdown),("beats.csv",csv_score(rows)),("paths.svg",drawing)):
            (work/filename).write_text(content,encoding="utf-8")
        os.rename(work, target)


def main():
    parser = argparse.ArgumentParser(description="把单人左右手交替的 siteswap 编成可保存的练习谱。")
    parser.add_argument("pattern", help="每拍一位，0–9 或 a–f。例如 423、501、531。")
    length = parser.add_mutually_exclusive_group()
    length.add_argument("--beats", type=int, default=12, help="练习长度，1–96 拍（默认 12）")
    length.add_argument("--cycle", action="store_true", help="配合 --ball 展开该球、相位和手别全部复位的一轮")
    parser.add_argument("--ball", metavar="ID", help="只跟练一个实体球（A、B、C 等），保留窗口两端的交接")
    parser.add_argument("--start", type=int, default=0, help="窗口第一拍（默认 0，可为负数）")
    parser.add_argument("--first", choices=("right", "left"), default="right", help="第 0 拍起手")
    parser.add_argument("--out", type=Path, help="把手谱、CSV 与 SVG 导出到新目录")
    args = parser.parse_args()
    if not 1 <= args.beats <= 96:
        parser.error("练习长度需在 1–96 拍范围内。")
    if args.cycle and args.ball is None:
        parser.error("--cycle 需指定 --ball 球号。")
    if args.ball is None and abs(args.start) > 999999:
        parser.error("窗口起拍需在 -999999 至 999999 之间。")
    first = "右" if args.first == "right" else "左"
    try:
        score = Score(args.pattern)
        count = args.beats
        if args.ball is not None:
            args.ball = args.ball.upper()
            period = score.ball_period(args.ball)
            if args.cycle:
                count = period
        if args.out:
            export(args.out, score, args.start, count, first, args.ball)
            print(f"已生成 {args.out}/score.md、beats.csv 与 paths.svg")
        else:
            if args.ball:
                rows=list(score.focus(args.ball,args.start,count,first))
                sys.stdout.write(focus_sheet(score,args.ball,args.start,count,first,rows))
            else:
                sys.stdout.write(sheet(score,args.start,count,first))
    except (ScoreError, OSError) as exc:
        parser.exit(2, f"无法编谱：{exc}\n")


if __name__ == "__main__":
    main()
