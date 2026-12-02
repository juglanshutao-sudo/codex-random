"""Roster repair command-line entry point."""
import argparse
import csv
import json
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from roster import prepare, solve
from verify import audit


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')


def export(p, result, path):
    if path.exists():
        raise ValueError(f'output already exists: {path}; choose a new directory')
    path.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as scratch:
        out=Path(scratch)/'output'
        out.mkdir()
        save(out/'session.json',p)
        save(out/'result.json',result)
        message=f"{result['status']} | {result['nodes']} search nodes"
        a=result['assignment']
        if a is not None:
            errors,score=audit(p,a)
            if errors or score!=result['objective']:
                raise RuntimeError(f'output audit failed: {errors}, {score}')
            message+=f' | {score[0]} changed | squared workload {score[1]}'
            save(out/'next-session.json',dict(p,baseline=a))
            with (out/'schedule.csv').open('w',newline='',encoding='utf-8') as f, (out/'impact.csv').open('w',newline='',encoding='utf-8') as g:
                sched,impact=csv.writer(f),csv.writer(g)
                sched.writerow(['seat','start','end','skill','employee','locked'])
                impact.writerow(['seat','previous','current','effect'])
                for s in sorted(p['slots'],key=lambda s:(s['start'],s['id'])):
                    sid=s['id']
                    prev=p['baseline'].get(sid)
                    sched.writerow([sid,s['start'],s['end'],s['skill'],a[sid],sid in p['locked']])
                    impact.writerow([sid,prev,a[sid],'new' if prev is None else 'retained' if prev==a[sid] else 'reassigned'])
        witness=result['dead_end']
        if witness:
            message+=f" | blocked seat {witness['slot']} (see result.json)"
        (out/'brief.txt').write_text(message+'\n',encoding='utf-8')
        out.rename(path)
    print(message)


def main():
    parser=argparse.ArgumentParser(description='Repair a local roster and audit its assignments.')
    commands=parser.add_subparsers(dest='cmd',required=True)
    run=commands.add_parser('solve')
    run.add_argument('session')
    run.add_argument('output',type=Path)
    run.add_argument('--nodes',type=int,default=200000)
    run.add_argument('--seconds',type=float)
    run.add_argument('--absent',action='append',nargs=2,metavar=('EMPLOYEE','SEAT'),default=[])
    run.add_argument('--lock',action='append',default=[])
    check=commands.add_parser('verify')
    check.add_argument('session')
    check.add_argument('result')
    args=parser.parse_args()
    try:
        p=read(args.session)
        prepare(p)
        if args.cmd=='verify':
            result=read(args.result)
            if not isinstance(result,dict):
                raise ValueError('expected a result object')
            errors,score=audit(p,result.get('assignment'))
            if errors or result.get('objective')!=score:
                raise ValueError('; '.join(errors) or 'objective mismatch')
            print(f'verified feasible assignment and objective {score}')
            return 0
        people={e['id']:e for e in p['employees']}
        seats={s['id'] for s in p['slots']}
        for name,sid in args.absent:
            if name not in people or sid not in seats:
                raise ValueError(f'unknown absence: {name}, {sid}')
            available=people[name]['available']
            if sid in available:
                available.remove(sid)
        p['locked']=sorted(set(p['locked']).union(args.lock))
        result=solve(p,args.nodes,args.seconds)
        export(p,result,args.output)
        return {'optimal':0,'infeasible':3,'unknown':4}[result['status']]
    except (ValueError,OSError) as exc:
        print(f'error: {exc}',file=sys.stderr)
        return 2


if __name__=='__main__':
    sys.exit(main())
