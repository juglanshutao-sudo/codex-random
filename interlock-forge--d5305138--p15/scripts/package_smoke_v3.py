"""Verify the current wheel bytes, then resume searches under isolated Python."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge import __version__
from interlock_forge.model import write_json


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--wheel-dir',default='evidence/v3/wheel');parser.add_argument('--out-dir',default='evidence/v3/package');args=parser.parse_args()
    out=Path(args.out_dir).resolve();out.mkdir(parents=True,exist_ok=False);wheels=list(Path(args.wheel_dir).glob(f'interlock_forge-{__version__}-*.whl'))
    if len(wheels)!=1:raise ValueError('build exactly one current-version wheel first')
    wheel=wheels[0].resolve();checked=[]
    with zipfile.ZipFile(wheel) as archive:
        for path in sorted((ROOT/'interlock_forge').rglob('*')):
            if not path.is_file() or path.suffix not in ('.py','.json'):continue
            name=str(path.relative_to(ROOT));raw=path.read_bytes()
            if archive.read(name)!=raw:raise ValueError('stale wheel member: '+name)
            checked.append({'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
    bootstrap='import sys; sys.path.insert(0,sys.argv.pop(1)); from interlock_forge.cli import main; raise SystemExit(main())'
    steps=[];results=[]
    with tempfile.TemporaryDirectory(prefix='wheel-v3-',dir=ROOT/'evidence') as temp:
        target=Path(temp)/'site';working=Path(temp)/'workspace';working.mkdir()
        install=subprocess.run([sys.executable,'-m','pip','install','--no-deps','--no-compile','--target',str(target),str(wheel)],capture_output=True,text=True);(out/'install.txt').write_text(install.stdout+install.stderr)
        if install.returncode:raise ValueError('isolated wheel install failed')
        check='import sys,pathlib; sys.path.insert(0,sys.argv[1]); import interlock_forge; assert pathlib.Path(interlock_forge.__file__).is_relative_to(pathlib.Path(sys.argv[1])); print(interlock_forge.__version__)'
        version=subprocess.check_output([sys.executable,'-I','-c',check,str(target)],cwd=working,text=True).strip()
        if version!=__version__:raise ValueError('wrong installed version')
        def cli(*args):
            run=subprocess.run([sys.executable,'-I','-c',bootstrap,str(target),*args],cwd=working,capture_output=True,text=True,timeout=60)
            steps.append({'arguments':list(args),'returncode':run.returncode,'stdout':run.stdout.strip(),'stderr':run.stderr.strip()})
            if run.returncode:raise ValueError('installed CLI failed: '+repr(args)+'\n'+run.stdout+run.stderr)
        for slug,units in (('apprentice',47),('paired-slide',4083),('changed-key',108190)):
            recipe=slug+'.json';checkpoint=slug+'.gz';solution=slug+'.solution.json'
            cli('init',recipe,'--preset',slug);cli('solve',recipe,'--work','1','--checkpoint',checkpoint)
            stopped=json.loads((working/solution).read_text())
            if stopped['reason']!='work_budget' or stopped['session_work_units']!=1:raise ValueError('installed work budget changed')
            cli('resume',recipe,checkpoint,'--add-work','5000000','--pause-after','17');paused=json.loads((working/solution).read_text())
            if paused['reason']!='manual_pause' or paused['session_work_units']!=18:raise ValueError('installed pause did not preserve counts')
            cli('resume',recipe,checkpoint);cli('validate',recipe,solution);result=json.loads((working/solution).read_text())
            if result['status']!='solved' or result['session_work_units']!=units or not result['targets_met']:raise ValueError('installed resumed result changed')
            results.append({'preset':slug,'work_units':units,'metrics':result['metrics'],'first_release':result['first_release'],'search_tasks':result['search_tasks'],'validation':result['validation']})
        cli('export','changed-key.json','--solution','changed-key.solution.json','--out-dir','parts');cli('mesh-check','parts/A.stl');cli('checkpoint-info','changed-key.gz')
    write_json(out/'package-smoke.json',{'version':version,'wheel':str(wheel.relative_to(ROOT)),'wheel_sha256':hashlib.sha256(wheel.read_bytes()).hexdigest(),'source_members_compared_byte_for_byte':checked,'isolated_python_flag':'-I','import_location_asserted_inside_install_target':True,'no_source_tree_import':True,'fresh_process_per_step':True,'steps':steps,'design_results':results,'result':'passed'})
    print('Installed',version,': three packaged designs budget/pause/resume/validate; manufacture and checkpoint-info passed; wheel source bytes match.')


if __name__=='__main__':main()
