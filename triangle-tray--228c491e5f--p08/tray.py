#!/usr/bin/env python3
"""Coordinate a single independent-response triangle difference test."""
import argparse
from contextlib import closing
import json
import sqlite3
import sys
import paper
import session


def main():
    p=argparse.ArgumentParser(description="三杯盲评 · 准备三杯样品，给每人一张独立评审卡，再核对并封存收卷")
    sub=p.add_subparsers(dest="command",required=True)
    q=sub.add_parser("prepare",help="预登记并冻结新场次")
    q.add_argument("session",help="新建的工作人员数据库路径")
    q.add_argument("--a",required=True,help="原料/批次 A 的代号")
    q.add_argument("--b",required=True,help="原料/批次 B 的代号")
    q.add_argument("--people",type=int,required=True,help="独立评审人数（1–300）")
    q.add_argument("--alpha",default="0.05",help="预登记 α，可用小数或分数（默认 0.05）")
    q=sub.add_parser("print",help="从冻结场次重印盲卡及厨房摆样单")
    q.add_argument("session")
    q.add_argument("directory",help="新建的打印目录")
    for cmd,label in (("check","查重、查错及点收，显示缺席与未收回卡号"),("seal","锁定整份回收 CSV")):
        q=sub.add_parser(cmd,help=label)
        q.add_argument("session")
        q.add_argument("csv",help="完整 CSV 快照，表头 card,choice,status,reason（兼容原两列）")
        if cmd=="seal":
            q.add_argument("--accept-missing",action="store_true",help="已核对仍未收回的卡，将其排除于有效人数")
    q=sub.add_parser("report",help="查看封存统计")
    q.add_argument("session")
    q.add_argument("--json",action="store_true")
    q=sub.add_parser("archive",help="导出含制备键和原始答卷的工作人员档案")
    q.add_argument("session")
    q.add_argument("zip",help="新的 ZIP 文件")
    args=p.parse_args()
    try:
        if args.command=="prepare":
            plan=session.prepare(args.session,args.a,args.b,args.people,args.alpha)
            print(f'场次 {plan["id"]} 已冻结，{len(plan["trays"])} 盘。使用 print 出纸。')
        elif args.command=="print":
            with closing(session.connect(args.session)) as db:
                paper.export_print(args.directory, session.read_plan(db))
            print("评审仅领取 panel 内的评审卡；staff 内含样品身份，仅供备样与回收。")
        elif args.command in ("check","seal"):
            seal=args.command=="seal"
            counts=session.check_or_seal(args.session,args.csv,seal,getattr(args,"accept_missing",False))
            print(f'有效 {counts["valid"]}；已回无效 {len(counts["invalid"])}；确认缺席 {len(counts["absent"])}；未收回 {len(counts["missing"])}。')
            for key,label in (("invalid","已回无效"),("absent","缺席"),("missing","未收回")):
                if counts[key]: print(label+"　"+", ".join(counts[key]))
            if seal: print("场次已封存。使用 report 查阅结果。")
        elif args.command=="report":
            _,_,report,_=session.closed(args.session)
            print(json.dumps(report,ensure_ascii=False,indent=2) if args.json else paper.report_text(report),end="\n" if args.json else "")
        else:
            paper.archive(args.zip,session.closed(args.session))
            print("已导出工作人员档案。")
    except (ValueError,OSError,sqlite3.Error) as err:
        p.exit(2,f"无法完成：{err}\n")

if __name__=="__main__":
    main()
