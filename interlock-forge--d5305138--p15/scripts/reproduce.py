"""Recreate current proofs and optional media in a fresh directory."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from interlock_forge.model import load_recipe,write_json
from interlock_forge.solver import analyse
from interlock_forge.validator import validate_trace
from interlock_forge.exporter import export_bundle

def main():
    p=argparse.ArgumentParser();p.add_argument('--out-dir',default='reproduced');p.add_argument('--render',action='store_true');p.add_argument('--video',action='store_true');p.add_argument('--blender',action='store_true');a=p.parse_args();out=Path(a.out_dir)
    if out.exists() and any(out.iterdir()):p.error('destination must be empty')
    out.mkdir(parents=True,exist_ok=True)
    run=subprocess.run([sys.executable,'-m','unittest','discover','-v'],cwd=ROOT,text=True,capture_output=True);(out/'tests.txt').write_text(run.stdout+run.stderr)
    if run.returncode:raise SystemExit('Tests failed; see '+str(out/'tests.txt'))
    reports=[]
    for slug in ('apprentice','paired-slide','changed-key'):
        r=load_recipe(ROOT/'examples'/f'{slug}.json');s=analyse(r);v=validate_trace(r,s)
        if s['status']!='solved' or not s['targets_met'] or not v['valid']:raise SystemExit(f'{slug}: verification did not pass')
        work=out/slug;manifest=export_bundle(r,s,work/'parts');write_json(work/'solution.json',s);write_json(work/'validation.json',v)
        if a.render:
            from interlock_forge.render import render_publication
            render_publication(r,s,work/'media',video=a.video,blender=a.blender)
        reports.append({'study':slug,'recipe_hash':r['fingerprint'],'metrics':s['metrics'],'first_release':s['first_release'],'validation':v,'parts':len(manifest['parts'])})
        print(f"{slug}: verified {len(manifest['parts'])} parts, levels {s['metrics']['level_profile']}")
    write_json(out/'results.json',reports)

if __name__=='__main__':main()
