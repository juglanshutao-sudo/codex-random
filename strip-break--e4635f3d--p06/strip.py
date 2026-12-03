#!/usr/bin/env python3
"""纸条断点：从试验曲线生成可重开的逐条复核档案。"""
import argparse
import csv
import sys
from pathlib import Path

from report import STATUS, export, num
from tensile import Invalid, digest, read_input, read_session, result, revise, write_session

def parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    imp=sub.add_parser('import',help='读取 specimens.csv 与 curves.csv')
    imp.add_argument('folder',type=Path)
    imp.add_argument('--batch',required=True)
    imp.add_argument('--out',required=True,type=Path)
    show=sub.add_parser('inspect',help='检查批次、指定试条或其原始样点')
    show.add_argument('session',type=Path)
    show.add_argument('id',nargs='?')
    show.add_argument('--samples',action='store_true')
    decision=sub.add_parser('review',help='记录裁决并保存新版本')
    decision.add_argument('session',type=Path)
    decision.add_argument('id')
    decision.add_argument('status',choices=STATUS)
    decision.add_argument('--start',type=int,help='起算样点，编号从 1 开始')
    decision.add_argument('--end-search',type=int,help='搜索峰值的最后一个样点，0 恢复全长')
    decision.add_argument('--fracture',type=int,help='实际观察到断裂的样点，0 清除记录')
    decision.add_argument('--reason',default='',help='重测原因')
    decision.add_argument('--note',required=True,help='核对依据或操作记录')
    decision.add_argument('--out',required=True,type=Path)
    exp=sub.add_parser('export',help='写出报告、CSV 和可复开档案')
    exp.add_argument('session',type=Path)
    exp.add_argument('folder',type=Path)
    return p

def inspect(doc,ident,samples):
    if ident is None and samples:
        raise Invalid("--samples 须指定试条编号")
    if ident is not None and ident not in doc['members']:
        raise Invalid(f"未知试条 {ident}")
    print(f"{doc['batch']}　·　{len(doc['members'])} 条　·　修订 {len(doc['history'])}")
    print("试条 / 方向 / 裁决　　峰值　　峰值处伸长　　抗张强度　　吸能　　断裂伸长")
    for m in (doc['members'].values() if ident is None else [doc['members'][ident]]):
        r=result(m)
        print(f"{m['id']} / {m['direction']} / {STATUS[r['status']]}　{num(r['peak_load'])} {r['load_unit']}　"
              f"{num(r['peak_strain_pct'])}%　{num(r['strength_kN_m'])} kN/m　{num(r['tea_J_m2'])} J/m²　{num(r['break_strain_pct'])}%")
        if ident:
            print(f"{m['method']}　起算 {r['start_sample']}，搜索终点 {r['search_end']}，首次峰 {r['peak_sample'] or '未定'}，峰后 {num(r['tail_samples'])} 点，"
                  f"断裂点 {r['break_sample'] or '未记录'}；原载荷基线 {num(r['start_load'])} {r['load_unit']}，峰前功 {num(r['work_J'])} J")
            print(f"现场观察　{m['observation'] or '—'}\n复核记录　{r['review_note'] or '—'}　{r['reason']}")
            if r['diagnostic']:
                print(f"曲线诊断　{r['diagnostic']}")
            print("通道　"+("原始力–伸长" if m['x_mode']=='force-extension' else "发表应力–应变；原始峰力未提供"))

        if samples:
            print(f"样点　伸长 [{m['x_unit']}]　载荷 [{m['y_unit']}]　区间")
            for i,(x,y) in enumerate(m['points'],1):
                if r['peak_sample'] is None:
                    stage = "原始记录"
                elif i>r['search_end']:
                    stage = "窗口外"
                elif i<r['start_sample']:
                    stage = "预载前"
                else:
                    stage = "峰后" if i>r['peak_sample'] else "积分"
                labels=[stage]
                for key,label in (('start_sample','起算'),('peak_sample','峰值'),('break_sample','断裂')):
                    if i==r[key]:
                        labels.append(label)
                print(f"{i}\t{x:g}\t{y:g}\t{' / '.join(labels)}")

def main(argv=None):
    args=parser().parse_args(argv)
    try:
        if args.cmd=='import':
            doc=read_input(args.folder,args.batch)
            write_session(doc,args.out)
            unavailable=sum(result(m)['calculation']=='unavailable' for m in doc['members'].values())
            print(f"已导入 {len(doc['members'])} 条　{args.out}　全部待复核；其中 {unavailable} 条暂无可计算加载段")
        else:
            doc=read_session(args.session)
            if args.cmd=='inspect':
                inspect(doc,args.id,args.samples)
            elif args.cmd=='review':
                revise(doc,args.id,args.status,args.start,args.fracture,args.reason,args.note,args.end_search)
                write_session(doc,args.out)
                print(f"{args.id}　{STATUS[args.status]}　修订 {len(doc['history'])}　{args.out}")
            else:
                export(doc,args.folder)
                print(f"{args.folder}/report.html　档案 {digest(doc)[:12]}")
        return 0
    except (OSError,Invalid,UnicodeError,csv.Error,OverflowError) as e:
        print(f"未写入结果：{e}",file=sys.stderr)
        return 2

if __name__=='__main__':
    raise SystemExit(main())
