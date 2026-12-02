#!/usr/bin/env python3
"""两锅之间 · Artisan 烘焙阶段对照"""
import argparse
import csv
import json
import math
import os
import tempfile
from pathlib import Path

from phase_math import compare
from profile_io import read_profile
from sheet import svg_sheet

def write_csv(path, rows, header=None):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=header or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('A',type=Path,help='基准批次导出')
    p.add_argument('B',type=Path,help='对照批次导出')
    p.add_argument('--map',type=Path,metavar='JSON',help='两批独立列名、单位、事件侧表配置')
    p.add_argument('--max-gap',type=float,default=15,metavar='SECONDS',help='允许插值的最大相邻采样间隔（默认 15 秒）')
    p.add_argument('--out',type=Path,help='新输出目录（省略时创建临时结果目录）')
    args=p.parse_args()
    try:
        if not math.isfinite(args.max_gap) or args.max_gap<=0:
            raise ValueError('--max-gap 必须为有限正数')
        config = json.loads(args.map.read_text(encoding='utf-8-sig')) if args.map else {}
        if not isinstance(config,dict) or set(config)-{'A','B'}:
            raise ValueError('映射顶层仅接受对象 A 和 B')
        folder = args.map.parent if args.map else Path.cwd()
        profiles=[read_profile(path,config.get(key,{}),folder) for path,key in ((args.A,'A'),(args.B,'B'))]
        a,b = profiles
        stats,pieces,gaps = compare(a,b,args.max_gap)
        sheet=svg_sheet(a,b,stats,pieces,gaps)
        out=args.out
        if out is not None:
            if out.exists():
                raise ValueError(f'输出路径已存在：{out}；请指定新的结果目录')
            out.parent.mkdir(parents=True,exist_ok=True)
        # No export is exposed until all six files are ready.
        with tempfile.TemporaryDirectory(prefix='.roast-',dir=out.parent if out else None) as temp:
            stage=Path(temp)/'report'
            stage.mkdir()
            write_csv(stage/'phases.csv',stats)
            write_csv(stage/'intervals.csv',pieces)
            write_csv(stage/'gaps.csv',gaps,['phase','p0','p1','A0_s','A1_s','B0_s','B1_s','A_gap','B_gap'])
            write_csv(stage/'events.csv',[dict(batch=key,event=ev,raw_s=item['seconds'],source=' / '.join(item['sources']))
                                         for key,prof in zip('AB',profiles) for ev,item in prof.source['events'].items()])
            summary={'max_gap_s':args.max_gap,'A':a.source,'B':b.source,'phases':stats,'gap_windows':len(gaps)}
            (stage/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
            (stage/'sheet.svg').write_text(sheet,encoding='utf-8')
            if out is None:
                out = Path(tempfile.mkdtemp(prefix='roast-report-'))
            os.rename(stage,out)
        for s in stats:
            mae = '无共同观测' if s['mean_abs_C'] is None else f'{s["mean_abs_C"]:.2f} °C'
            print(f'{s["phase"]}  B−A {s["delta_s"]:+g} 秒   共同覆盖 {s["common_fraction"]:.1%}   平均绝对温差 {mae}')
        print(f'缺口 {len(gaps)} 段 · {out.resolve()}')
    except (ValueError,OSError,csv.Error,TypeError) as e:
        p.exit(2,f'无法完成对照：{e}\n')

if __name__=='__main__':
    main()
