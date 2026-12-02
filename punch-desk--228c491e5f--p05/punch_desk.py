#!/usr/bin/env python3
"""Reconcile ordered individual orienteering punch cards offline."""
import argparse
import csv
import sys
from pathlib import Path

from event_files import load_event
from reports import card_text, export


def main(argv=None):
    parser = argparse.ArgumentParser(description="指卡复核台 · 固定顺序个人赛成绩与申诉工作纸")
    commands = parser.add_subparsers(dest="command",required=True)
    score = commands.add_parser("score",help="核对全场并导出")
    score.add_argument("--out",type=Path,required=True,help="新建输出目录")
    card = commands.add_parser("card",help="检查一名选手的分段与原始对应")
    card.add_argument("--bib",required=True,help="号码布编号，保留前导零")
    for cmd in (score, card):
        cmd.add_argument("event",type=Path,help="存放 courses.csv、runners.csv、punches.csv 的目录")
        cmd.add_argument("--mapping",type=Path,help="自定义表头映射 JSON")
        cmd.add_argument("--corrections",type=Path,help="组别更正 CSV")
    args = parser.parse_args(argv)
    try:
        records = load_event(args.event,args.mapping,args.corrections)
        if args.command == "score":
            export(records,args.out)
            print(f'{args.out}  ·  {len(records)} entrants  ·  {sum(r["rank"] is not None for r in records)} ranked'
                  f'  ·  {sum(bool(r["issues"]) for r in records)} review sheets')
        else:
            selected = next((r for r in records if r["bib"] == args.bib),None)
            if selected is None:
                raise ValueError(f"unknown bib {args.bib!r}")
            print(card_text(selected))
    except (ValueError, OSError, csv.Error) as exc:
        print(f"指卡复核台: {exc}",file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
