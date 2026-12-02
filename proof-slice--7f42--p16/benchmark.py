"""Paired Linux memory/cost probe. Worker processes isolate each replay mode."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
import time
import tracemalloc

from proofslice import dependency_plan,render
from vipr import Certificate


def model(steps, bits, shape):
    rhs=f'{2**bits+1}/{2**bits+3}'
    vec='4 0 1 1 -3 2 7 3 -2'
    lines=['VER 1.1','VAR 4','a b c d','INT 0','OBJ min',vec,
           'CON 1 0','base G '+rhs+' '+vec,'RTP range '+rhs+' inf','SOL 0',f'DER {steps}']
    for j in range(1,steps+1):
        # Prefix rows in the sparse case are valid dead ends. The full chain
        # proves the same claim from the same model and retains all its links.
        ref = j-1 if shape=='chain' else 0
        hint = j+1 if shape=='chain' and j<steps else j
        scale = 1 if j==steps else 2
        factor = Fraction(scale,1 if ref==0 else 2)
        coefficients = 'OBJ' if j==steps else '4 0 2 1 -6 2 14 3 -4'
        bound = scale*Fraction(rhs)
        lines.append(f'd{j} G {bound} {coefficients} {{ lin 1 {ref} {factor} }} {hint}')
    return '\n'.join(lines)+'\n'


def worker(path, mode):
    tracemalloc.start()
    start=time.perf_counter_ns()
    with path.open() as stream:
        cert=Certificate(stream,release=mode=='release')
    elapsed=time.perf_counter_ns()-start
    peak=tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    result=dict(mode=mode,replay_ns=elapsed,peak_python_bytes=peak,
                peak_linux_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                max_live_derived_rows=cert.peak_live)
    if mode=='retain':
        target=len(cert.rows)-1
        times=[]
        for _ in range(11):
            start=time.perf_counter_ns()
            order,_,_=dependency_plan(cert,target)
            times.append(time.perf_counter_ns()-start)
        data,_=render(cert,target)
        result.update(dependency_plan_ns=times,slice_derivations=len(order),
                      slice_bytes=len(data.encode()),slice_sha256=hashlib.sha256(data.encode()).hexdigest())
    return result


def reference(checker,path):
    res=subprocess.run([checker,str(path)],capture_output=True,text=True,timeout=45)
    success=res.returncode==0 and 'Successfully verified' in res.stdout
    if not success:
        raise RuntimeError(f'reference rejected {path.name}: {res.stderr[-400:]}')
    return dict(exit=res.returncode,success=success)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--worker',type=Path)
    p.add_argument('--mode',choices=['release','retain'])
    p.add_argument('--viprchk',help='also run pinned reference on every source and output')
    args=p.parse_args()
    if args.worker:
        print(json.dumps(worker(args.worker,args.mode)))
        return
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'source.vipr'
        for n,bits,shape in [(64,8,'sparse'),(800,8,'sparse'),(800,8,'chain'),(800,160,'chain')]:
            data=model(n,bits,shape)
            path.write_text(data)
            case=dict(derivations=n,rational_bits=bits,topology=shape,source_bytes=len(data.encode()),
                      source_sha256=hashlib.sha256(data.encode()).hexdigest(),trials=[])
            for trial in range(3):
                for mode in (('retain','release') if trial%2==0 else ('release','retain')):
                    out=subprocess.check_output([sys.executable,__file__,'--worker',str(path),'--mode',mode],text=True)
                    case['trials'].append(dict(trial=trial+1,**json.loads(out)))
            if args.viprchk:
                with path.open() as stream:
                    cert=Certificate(stream)
                sliced=path.with_name('slice.vipr')
                sliced.write_text(render(cert,len(cert.rows)-1)[0])
                case['reference']={'source':reference(args.viprchk,path),'slice':reference(args.viprchk,sliced)}
            results.append(case)
    print(json.dumps(dict(python=platform.python_version(),platform=platform.platform(),
        cpu_count=os.cpu_count(),cases=results),indent=2))


if __name__=='__main__':
    main()
