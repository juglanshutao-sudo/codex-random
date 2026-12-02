"""Stop Count. Python standard library, no network or inputs beyond CLI arguments."""
import argparse
import csv
import gzip
import io
import json
import sys
from pathlib import Path

from stopcount import analyze


def display(value):
    return format(value,'.14g') if isinstance(value,float) else value


def csv_writer(stream, first):
    writer = csv.DictWriter(stream, fieldnames=first, lineterminator='\n')
    writer.writeheader()
    return writer


def write(writer, row):
    writer.writerow({key:display(x) for key,x in row.items()})


def study(out):
    out.mkdir(parents=True, exist_ok=True)
    # A deterministic gzip header keeps bytewise reruns comparable.
    with (out/'states.csv.gz').open('wb') as binary, gzip.GzipFile(
            fileobj=binary, filename='', mode='wb', mtime=0) as zipped, io.TextIOWrapper(
            zipped, encoding='utf8',newline='') as states, (out/'summary.csv').open(
            'w',encoding='utf8',newline='') as summary:
        sw = rw = None
        count = state_count = 0
        for p in (.05,.1,.25,.5,.8,.95):
            configs = [('fixed',0,c) for c in (12,30)]
            for r in (1,3,6):
                configs += [('capped',r,c) for c in (12,30)] + [('inverse',r,0)]
            for design,r,c in configs:
                rows, metrics = analyze(design,r,p,cap=c)
                tag = dict(design=design,r=r or '',cap=c or '',p=p,
                           limit=600 if design=='inverse' else '',confidence=.95)
                result = {**tag,**metrics}
                if sw is None:
                    sw = csv_writer(summary,result)
                    rw = csv_writer(states,{**tag,**rows[0]})
                write(sw,result)
                for row in rows:
                    write(rw,{**tag,**row})
                count += 1
                state_count += len(rows)
    print(f'{count} scenarios, {state_count} terminal states -> {out}')


def main():
    parser = argparse.ArgumentParser(description='独立伯努利试验的停止规则对照')
    sub = parser.add_subparsers(dest='cmd',required=True)
    case = sub.add_parser('case',help='枚举指定条件')
    case.add_argument('design', choices=['fixed','inverse','capped'])
    case.add_argument('--p',type=float,required=True)
    case.add_argument('--r',type=int,default=3)
    case.add_argument('--cap',type=int,default=30)
    case.add_argument('--limit',type=int,default=600)
    case.add_argument('--confidence',type=float,default=.95)
    case.add_argument('--states',action='store_true',help='JSON 同时输出每个终止状态')
    experiment = sub.add_parser('study',help='重建预置实验')
    experiment.add_argument('--out',required=True,type=Path)
    args = parser.parse_args()
    try:
        if args.cmd == 'study':
            study(args.out)
        else:
            rows, summary = analyze(args.design,args.r,args.p,args.cap,args.limit,args.confidence)
            result = dict(design=args.design,p=args.p,confidence=args.confidence,
                          r=None if args.design=='fixed' else args.r,
                          cap=None if args.design=='inverse' else args.cap,
                          limit=args.limit if args.design=='inverse' else None,summary=summary)
            if args.states:
                result['states'] = rows
            print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.exit(2,f'error: {exc}\n')


if __name__ == '__main__':
    main()
