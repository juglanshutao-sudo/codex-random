"""Stop Count. Python standard library, no network or inputs beyond CLI arguments."""
import argparse
import csv
import gzip
import io
import json
from contextlib import ExitStack
from pathlib import Path

from stopcount import analyze, matched_fixed, matching_cost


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
    # An empty gzip filename and fixed time keep repeated archives comparable.
    with ExitStack() as files:
        def open_table(name):
            path = out / name
            if name.endswith('.gz'):
                binary = files.enter_context(path.open('wb'))
                zipped = files.enter_context(gzip.GzipFile(
                    fileobj=binary, filename='', mode='wb', mtime=0))
                return files.enter_context(io.TextIOWrapper(zipped,encoding='utf8',newline=''))
            return files.enter_context(path.open('w',encoding='utf8',newline=''))

        states = open_table('states.csv.gz')
        summary = open_table('summary.csv')
        match_states = open_table('matched-states.csv.gz')
        match_summary = open_table('matched.csv')
        sw = rw = mw = msw = None
        count = state_count = match_count = match_state_count = 0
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
                if design != 'fixed':
                    cost = matching_cost(design,r,c,p)
                    mixed, comparison = matched_fixed(cost,p)
                    if mw is None:
                        mw = csv_writer(match_summary,{**tag,**comparison})
                        msw = csv_writer(match_states,{**tag,**mixed[0]})
                    write(mw,{**tag,**comparison})
                    for row in mixed:
                        write(msw,{**tag,**row})
                    match_count += 1
                    match_state_count += len(mixed)
    print(f'{count} scenarios, {state_count} terminal states; ' 
          f'{match_count} matched controls, {match_state_count} control states -> {out}')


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
    case.add_argument('--match-cost',action='store_true',
                      help='在同一真值下，混合相邻固定次数以匹配平均成本（至多 512）')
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
            if args.match_cost:
                if args.design == 'fixed':
                    raise ValueError('--match-cost applies to capped or inverse designs')
                cost = matching_cost(args.design,args.r,args.cap,args.p)
                mixed, comparison = matched_fixed(cost,args.p,args.confidence)
                result['matched_fixed'] = comparison
                if args.states:
                    result['matched_states'] = mixed
            if args.states:
                result['states'] = rows
            print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.exit(2,f'error: {exc}\n')


if __name__ == '__main__':
    main()
