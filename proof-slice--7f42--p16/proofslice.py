#!/usr/bin/env python3
"""Audit a certificate, enumerate derived rows, or export one globally proved bound."""
import argparse
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from vipr import Certificate, Problem


def sparse(vector):
    return ' '.join([str(len(vector))] + [f'{i} {v}' for i,v in sorted(vector.items())])


def target_index(cert, selector):
    if selector == '@last':
        i = len(cert.rows)-1
    elif selector.startswith('#') and selector[1:].isdigit():
        try:
            i = int(selector[1:])
        except ValueError:
            i = -1
    else:
        i = cert.labels.get(selector,-1)
    if i not in cert.steps:
        raise Problem('target must identify a derived row by name, #index, or @last',status='target')
    return i


def dependency_plan(cert, target):
    needed, pending = set(), [target]
    while pending:
        j = pending.pop()
        if j in needed or j < cert.base:
            continue
        needed.add(j)
        pending.extend(cert.steps[j].refs)
    order = sorted(needed)
    remap = {old:cert.base+k for k,old in enumerate(order)}
    last = {}
    for j in order:
        for ref in cert.steps[j].refs:
            last[ref] = remap[j]
    return order, remap, last


def render(cert, target, side=None):
    row = cert.rows[target]
    assumptions = cert.assumptions(target)
    if assumptions:
        raise Problem('target depends on open branch assumptions', status='target',
                      index=target,open=[cert.rows[j].name for j in sorted(assumptions)])
    infeas = row.false()
    if not infeas and row.sense == 'E' and side is None:
        raise Problem('choose --side lower or --side upper for an equality',status='target')
    if side and not infeas and row.sense not in ('E','G' if side=='lower' else 'L'):
        raise Problem('selected side conflicts with target inequality',status='target')
    if infeas:
        objective, direction, rtp = cert.objective, cert.direction, 'infeas'
    else:
        lower = row.sense == 'G' or (row.sense == 'E' and side == 'lower')
        objective = row.lhs
        direction = 'min' if lower else 'max'
        rtp = f'range {row.rhs} inf' if lower else f'range -inf {row.rhs}'
    order, remap, last = dependency_plan(cert, target)
    def format_row(r):
        vector = 'OBJ' if r.lhs == objective else sparse(r.lhs)
        return f'{r.name} {r.sense} {r.rhs} {vector}'
    lines = ['% ProofSlice: closed derivation for ' + row.name, 'VER ' + cert.version,
             f'VAR {len(cert.names)}',' '.join(cert.names),f'INT {len(cert.ints)}',
             ' '.join(map(str,sorted(cert.ints))),'OBJ ' + direction,sparse(objective),
             f'CON {cert.base} {cert.bounds}']
    lines.extend(format_row(r) for r in cert.rows[:cert.base])
    lines.extend(['RTP '+rtp, 'SOL 0', f'DER {len(order)}'])
    for j in order:
        step = cert.steps[j]
        args = [str(remap.get(ref,ref)) for ref in step.refs]
        if step.rule in ('lin','rnd'):
            args = [str(len(args))] + [f'{ref} {w}' for ref,w in zip(args,step.weights)]
        reason = ' '.join([step.rule]+args)
        lines.append(f'{format_row(cert.rows[j])} {{ {reason} }} {last.get(j,-1)}')
    data = '\n'.join(lines)+'\n'
    Certificate(io.StringIO(data),release=True)
    return data,dict(target=row.name,original_index=target,new_index=remap[target],rtp=rtp,
                     model_rows=cert.base,original_derivations=len(cert.steps),slice_derivations=len(order),
                     objective=sparse(objective),direction=direction,old_to_new=remap)


def save(path,data,source):
    if path.resolve() == source.resolve() or (path.exists() and source.samefile(path)):
        raise Problem('output would overwrite the input',status='io')
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as stream:
        tmp = Path(stream.name)
        try:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            os.replace(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)


def run(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    for key,help_text in [('audit','replay the entire proof and validate RTP'),('rows','list derived rows and their open assumptions'),('slice','export a standalone VIPR bound or contradiction')]:
        p=sub.add_parser(key,help=help_text)
        p.add_argument('input',type=Path)
        if key=='slice':
            p.add_argument('target',help='derived row name, quoted #index, or @last')
            p.add_argument('-o','--output',required=True,type=Path)
            p.add_argument('--side',choices=['lower','upper'],help='endpoint to certify for an equality target')
    args=parser.parse_args(argv)
    try:
        with args.input.open(encoding='utf8') as inp:
            cert=Certificate(inp,release=args.cmd=='audit')
        if args.cmd=='slice':
            ix=target_index(cert,args.target)
            data,result=render(cert,ix,args.side)
            save(args.output,data,args.input)
            result.update(status='exported',bytes=len(data.encode()),output=str(args.output))
        elif args.cmd=='rows':
            result=dict(status='verified',rows=[dict(index=i,name=cert.rows[i].name,
                row=cert.rows[i].describe(),rule=s.rule,refs=s.refs,open=sorted(s.assumptions))
                for i,s in cert.steps.items()])
        else:
            result=dict(status='verified',version=cert.version,rtp=cert.rtp,
                        objective=cert.direction,lower=str(cert.lo) if cert.lo is not None else None,
                        upper=str(cert.hi) if cert.hi is not None else None,
                        model_rows=cert.base,solutions=cert.solution_count,derivations=cert.count,peak_live_derivations=cert.peak_live)
    except Problem as e:
        print(json.dumps(e.report,ensure_ascii=False,indent=2),file=sys.stderr)
        return {'invalid':2,'incomplete':3,'unsupported':4,'target':5,'io':6}[e.report['status']]
    except (OSError,UnicodeError) as e:
        print(json.dumps(dict(status='io',message=str(e)),ensure_ascii=False),file=sys.stderr)
        return 6
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0


if __name__=='__main__':
    sys.exit(run())
