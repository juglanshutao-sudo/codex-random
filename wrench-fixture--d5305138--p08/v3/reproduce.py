"""Fresh V1 regressions + V3 study, edit/replay/print workflow and package checks.

Original V1 evidence/demo files are not overwritten. All new evidence is under v3/.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from datetime import datetime,timezone
from fractions import Fraction
import hashlib
import json
import re
import subprocess
from wrench_fixture.model import Design,write_json
from wrench_fixture import __version__
from wrench_fixture.certified import adaptive_domain
from wrench_fixture.replay import verify_domain


def run():
    record={'started_utc':datetime.now(timezone.utc).isoformat(),'version':__version__,'commands':[]}
    def call(args,expected=0,cwd=ROOT):
        result=subprocess.run([sys.executable,*args],cwd=cwd,capture_output=True,text=True,timeout=90)
        item={'command':[sys.executable,*args],'cwd':str(cwd),'expected_exit':expected,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr}
        record['commands'].append(item)
        write_json(ROOT/'v3/evidence/reproduce.json',record)
        if result.returncode!=expected:raise RuntimeError(f"unexpected exit for {args}: {result.returncode}\n{result.stderr}")
        return result
    tests=call(['-m','unittest','discover','-s','tests','-v']);(ROOT/'v3/evidence/tests.txt').write_text(tests.stdout+tests.stderr)
    record['tests_passed']=int(re.search(r'Ran (\d+) tests',tests.stderr).group(1))
    call(['v3/underflow_probe.py','--phase','green'])
    record['rounding_fix_no_render_cli_probes']=3
    call(['v3/study.py'])
    prefix=['-m','wrench_fixture'];old='v3/evidence/v1-regression'
    commands=[['analyze','examples/bench_fixture.json','--out',old+'/bench','--case','drilling','--no-render'],
      ['analyze',old+'/bench/design.resolved.json','--out',old+'/reopened','--case','drilling','--no-render'],
      ['analyze','examples/opposed_jaws.json','--out',old+'/opposed','--case','lever_overload','--no-render'],
      ['analyze','examples/single_contact.json','--out',old+'/single','--no-render'],
      ['edit','examples/bench_fixture.json','--out',old+'/low.json','--name','Reduced-friction jaws','--mu','left_jaw=0.2','--mu','right_jaw=0.2'],
      ['edit','examples/bench_fixture.json','--out',old+'/missing.json','--name','Left support unavailable','--disable','support_A'],
      ['compare','examples/bench_fixture.json',old+'/low.json',old+'/missing.json','--out',old+'/comparison','--no-render'],
      ['scan','examples/opposed_jaws.json','--case','lift','--parameter','mu','--contact','left','--values','0,0.1,0.2,0.25,0.3,0.5,0.75,1','--out',old+'/friction-scan','--no-render'],
      ['scan','examples/bench_fixture.json','--case','drilling','--parameter','load','--values','0,0.5,1,1.5,1.7,1.8,2','--out',old+'/load-scan','--no-render']]
    for command in commands:call(prefix+command)
    one=json.loads((ROOT/old/'bench/report.json').read_text());two=json.loads((ROOT/old/'reopened/report.json').read_text())
    if one!=two:raise RuntimeError('V1 report save/reopen mismatch')
    record['v1_cli_workflows']=9;record['v1_reopened_report_equal']=True
    edit=['edit','examples/bench_fixture.json','--out','v3/examples/edited_fixture.json','--name','Offset jaw / revised capacity','--position-m','left_jaw=-0.065,0.004','--normal','left_jaw=1,0.08','--mu','right_jaw=0.32','--cap','support_A=105']
    call(prefix+edit);call(prefix+['validate','v3/examples/edited_fixture.json'])
    call(prefix+['refine','v3/examples/edited_fixture.json','--case','drilling','--out','v3/demo/edited','--budget','32','--tolerance','0.05'])
    call(prefix+['replay','v3/demo/edited/design.resolved.json','v3/demo/edited/certificate.json','--out','v3/demo/edited/replay-command.json'])
    call(['-m','wrench_fixture.replay','v3/demo/edited/design.resolved.json','v3/demo/edited/certificate.json','--out','v3/demo/edited/replay-standalone.json'])
    call(prefix+['refine','examples/bench_fixture.json','--case','drilling','--out','v3/demo/budget-limit','--budget','8','--tolerance','0.05'],3)
    call(prefix+['refine','examples/bench_fixture.json','--case','drilling','--out','v3/demo/bench','--budget','32','--tolerance','0.05'])
    for case in ['segment','disabled_point','outside_moment']:
        call(prefix+['refine','v3/examples/'+case+'.json','--case','slice','--out','v3/evidence/'+case,'--budget','16','--no-render'])
    call(prefix+['replay','examples/bench_fixture.json','v3/demo/edited/certificate.json','--out','v3/evidence/wrong-design-replay.json'],4)
    call(prefix+['edit','examples/bench_fixture.json','--out','v3/evidence/invalid-edit.json','--position-m','left_jaw=oops'],2)
    bad=json.loads((ROOT/'v3/demo/edited/certificate.json').read_text());bad['samples'][0]['support_exact']='-999';bad.pop('report_sha256')
    bad['report_sha256']=hashlib.sha256(json.dumps(bad,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    write_json(ROOT/'v3/evidence/tampered-certificate.json',bad)
    call(prefix+['replay','v3/demo/edited/design.resolved.json','v3/evidence/tampered-certificate.json','--out','v3/evidence/tampered-replay.json'],4)
    record['v3_cli_workflows']=13
    tiny='v3/evidence/ops-v3-001'
    subnormal=json.loads((ROOT/tiny/'tiny-cap-200.json').read_text())
    subnormal['name']='Smallest positive binary64 cap';subnormal['contacts'][0]['normal_cap']=float.fromhex('0x0.0000000000001p-1022')
    write_json(ROOT/tiny/'tiny-cap-subnormal.json',subnormal)
    for suffix in ('200','subnormal'):
        call(prefix+['refine',tiny+'/tiny-cap-'+suffix+'.json','--budget','1','--tolerance','0','--out',tiny+'/render-green-'+suffix],3)
    record['rounding_fix_default_render_cli_probes']=2
    call(['v3/make_figures.py'])
    scaled=Design.load(ROOT/'examples/opposed_jaws.json').edited(positions={'left':[-1e-12,0],'right':[1e-12,0]},mu={'left':1e-10,'right':1e-10},caps={'left':1e12,'right':1e12})
    cert=adaptive_domain(scaled,7e-11,tolerance=.01,budget=32);audit=verify_domain(scaled,cert)
    if not audit['passed']:raise RuntimeError(audit)
    scaled.save(ROOT/'v3/evidence/bad-scaling-design.json');write_json(ROOT/'v3/evidence/bad-scaling.json',cert);write_json(ROOT/'v3/evidence/bad-scaling-replay.json',audit)
    record['bad_scaling_max_raw_support_difference_n']=max(float(Fraction(s['lp'].get('candidate_support_difference_exact','0'))) for s in cert['samples'])
    target=ROOT/'out/v3-package-check';target.parent.mkdir(exist_ok=True)
    call(['-m','pip','install','--no-deps','--no-build-isolation','--no-cache-dir','--upgrade','--target',str(target),'.'])
    installed=f"import sys;from pathlib import Path;sys.path.insert(0,str(Path('v3-package-check').resolve()));import wrench_fixture;assert Path(wrench_fixture.__file__).resolve().is_relative_to(Path('v3-package-check').resolve());assert wrench_fixture.__version__=={__version__!r};from wrench_fixture.cli import main;raise SystemExit(main(sys.argv[1:]))"
    call(['-c',installed,'validate','../v3/examples/edited_fixture.json'],cwd=ROOT/'out')
    call(['-c',installed,'refine','../examples/opposed_jaws.json','--case','lift','--out','../v3/evidence/installed-refine','--budget','16','--no-render'],cwd=ROOT/'out')
    pure="import sys;from pathlib import Path;sys.path.insert(0,str(Path('v3-package-check').resolve()));import wrench_fixture.replay as rp;assert Path(rp.__file__).resolve().is_relative_to(Path('v3-package-check').resolve());result=rp.main(sys.argv[1:]);assert not any(n in sys.modules for n in ['numpy','scipy','matplotlib']);raise SystemExit(result)"
    call(['-c',pure,'../v3/evidence/installed-refine/design.resolved.json','../v3/evidence/installed-refine/certificate.json'],cwd=ROOT/'out')
    call(['-c',installed,'refine','../'+tiny+'/tiny-cap-300.json','--budget','1','--tolerance','0','--no-render','--out','../'+tiny+'/installed-tiny'],3,cwd=ROOT/'out')
    call(['-c',pure,'../'+tiny+'/installed-tiny/design.resolved.json','../'+tiny+'/installed-tiny/certificate.json'],cwd=ROOT/'out')
    record['installed_copy_checks']=5;record['completed_utc']=datetime.now(timezone.utc).isoformat();write_json(ROOT/'v3/evidence/reproduce.json',record)
    print(json.dumps({k:v for k,v in record.items() if k!='commands'},indent=2))


if __name__=='__main__':run()
