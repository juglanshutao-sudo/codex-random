"""Install the built wheel in isolation, then exercise its packaged workflow."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge.model import write_json

def main():
    wheels=list((ROOT/'evidence/wheel').glob('interlock_forge-1.0.1-*.whl'))
    if len(wheels)!=1:raise ValueError('build exactly one 1.0.1 wheel first')
    wheel=wheels[0];checked=[]
    with zipfile.ZipFile(wheel) as z:
        for path in sorted((ROOT/'interlock_forge').rglob('*')):
            if not path.is_file() or path.suffix not in ('.py','.json'):continue
            member=str(path.relative_to(ROOT))
            if z.read(member)!=path.read_bytes():raise ValueError('stale wheel member: '+member)
            checked.append(member)
    bootstrap='import sys; sys.path.insert(0,sys.argv.pop(1)); from interlock_forge.cli import main; raise SystemExit(main())'
    with tempfile.TemporaryDirectory(prefix='installed-check-',dir=ROOT/'evidence') as tmp:
        target=Path(tmp)/'site';working=Path(tmp)/'workspace';working.mkdir()
        install=subprocess.run([sys.executable,'-m','pip','install','--no-deps','--no-compile','--target',str(target),str(wheel)],capture_output=True,text=True);(ROOT/'evidence/recovery-wheel-install.txt').write_text(install.stdout+install.stderr)
        if install.returncode:raise ValueError('wheel installation failed')
        check='import sys,pathlib; sys.path.insert(0,sys.argv[1]); import interlock_forge; assert pathlib.Path(interlock_forge.__file__).is_relative_to(pathlib.Path(sys.argv[1])); print(interlock_forge.__version__)'
        version=subprocess.check_output([sys.executable,'-I','-c',check,str(target)],cwd=working,text=True).strip()
        if version!='1.0.1':raise ValueError('wrong installed version')
        steps=[]
        def cli(*args):
            run=subprocess.run([sys.executable,'-I','-c',bootstrap,str(target),*args],cwd=working,capture_output=True,text=True);steps.append({'arguments':list(args),'returncode':run.returncode,'stdout':run.stdout.strip(),'stderr':run.stderr.strip()})
            if run.returncode:raise ValueError('installed CLI failed: '+str(args)+'\n'+run.stdout+run.stderr)
        for slug in ('apprentice','paired-slide','changed-key'):
            cli('init',slug+'.json','--preset',slug);cli('solve',slug+'.json');cli('validate',slug+'.json',slug+'.solution.json')
        cli('solve','paired-slide.json','--states','1','-o','bounded.json');bounded=json.loads((working/'bounded.json').read_text())
        if bounded['status']!='unknown' or bounded['reason']!='state_budget' or bounded['discovered']!=1:raise ValueError('installed state budget changed')
        cli('export','changed-key.json','--solution','changed-key.solution.json','--out-dir','parts');cli('mesh-check','parts/A.stl')
    write_json(ROOT/'evidence/package-smoke.json',{'version':version,'wheel':str(wheel.relative_to(ROOT)),'wheel_sha256':hashlib.sha256(wheel.read_bytes()).hexdigest(),'source_members_compared_byte_for_byte':checked,'isolated_python_flag':'-I','import_location_asserted_inside_install_target':True,'steps':steps,'result':'passed'});print('Installed 1.0.1: all three packaged designs solve/validate; export and state cap pass; source members match wheel.')

if __name__=='__main__':main()
