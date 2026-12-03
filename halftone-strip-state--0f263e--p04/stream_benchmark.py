"""Generate a tall P5 chart, interrupt actual processes, and verify PBM scanlines."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np


def run_benchmark(out, width=383, height=12001):
    if width<2 or height<15: raise ValueError('use width >= 2 and height >= 15')
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp); image=root/'chart.pgm'; x=np.arange(width,dtype='int64')
        with image.open('wb') as f:
            f.write(f'P5\n{width} {height}\n255\n'.encode())
            for y in range(height):
                f.write(((3*x + y//17 + 73*(x>(y*7)%width))%256).astype('uint8').tobytes())
        def launch(name, flags):
            # Each worker executes the public CLI in a fresh interpreter; Linux RSS
            # includes the interpreter, imported libraries and the row buffers.
            result=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--worker','stream',
                                   str(image),'--out',str(root/name),*map(str,flags)],check=True,text=True,capture_output=True)
            report=json.loads(result.stdout)
            if sys.platform.startswith('linux'):
                report['process_peak_rss_kib']=int(result.stderr.splitlines()[-1])
            return report
        short=launch('short.pbm',['--block-rows',32,'--until',min(300,height)])
        full=launch('full.pbm',['--block-rows',32]); jobs=[]; files=[]; ck=None
        cuts=[height//7, height//2+1, height-2, height]
        for i,end in enumerate(cuts):
            file=f'strip-{i}.pbm'; following=root/f'row-{end}.json'
            flags=['--block-rows',[1,17,31,2][i],'--until',end,'--state-out',following]
            if ck: flags+=['--resume',ck]
            jobs.append(launch(file,flags));files.append(file);ck=following
        unequal=0; total=0; digest=hashlib.sha256()
        def skip_header(f):
            assert f.readline()==b'P4\n'; return list(map(int,f.readline().split()))
        with (root/'full.pbm').open('rb') as baseline:
            assert skip_header(baseline)==[width,height]
            for file,job in zip(files,jobs):
                with (root/file).open('rb') as piece:
                    assert skip_header(piece)==[width,job['end_exclusive']-job['first_row']]
                    while block:=piece.read(65536):
                        ref=baseline.read(len(block)); assert len(ref)==len(block)
                        unequal+=sum(a!=b for a,b in zip(block,ref));total+=len(block);digest.update(block)
            assert not baseline.read(1)
        result=dict(generator='(3*x + floor(y/17) + 73*(x > (7*y mod width))) mod 256',
                    shape=[height,width],peak_source_block_rows=32,checkpoint_rows=cuts[:-1],
                    actual_processes=2+len(jobs),short_control=short,renders=[full,*jobs],raster_payload_bytes=total,
                    unequal_packed_bytes=unequal,joined_payload_sha256=digest.hexdigest())
        if unequal: raise ValueError(f'{unequal} packed bytes differed')
        out.write_text(json.dumps(result,indent=2)+'\n');return result


if __name__=='__main__':
    if sys.argv[1:2]==['--worker']:
        from strip_lab import main
        del sys.argv[1]; main()
        if sys.platform.startswith('linux'):
            import resource
            print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,file=sys.stderr)
        sys.exit(0)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--width',type=int,default=383);p.add_argument('--height',type=int,default=12001)
    args=p.parse_args();r=run_benchmark(args.out,args.width,args.height)
    print(f"{r['shape']}, {r['actual_processes']} processes, {r['raster_payload_bytes']} bytes, {r['unequal_packed_bytes']} different")
