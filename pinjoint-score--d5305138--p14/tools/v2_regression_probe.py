"""Actual CLI probes for the two independent findings; all mutation is owner-isolated."""
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]

def digest_tree(path):
    return {p.relative_to(path).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(path.rglob('*')) if p.is_file()}

def main():
    p=argparse.ArgumentParser();p.add_argument('--phase',required=True);a=p.parse_args()
    out=ROOT/'evidence'/'v2'/a.phase
    out.mkdir(parents=True,exist_ok=False)
    records=[]
    def call(label,args):
        r=subprocess.run([sys.executable,'-m','pinjoint',*map(str,args)],cwd=ROOT,capture_output=True,text=True)
        (out/(label+'.stdout.txt')).write_text(r.stdout);(out/(label+'.stderr.txt')).write_text(r.stderr)
        record={'label':label,'argv':['python3','-m','pinjoint',*map(str,args)],'exit':r.returncode}
        records.append(record);return r
    for name in ('nan-residual','nan-rotation'):
        src=ROOT/'docs/reviews/creative-v1-evidence/recovery-probes-01'/name
        dest=out/name;dest.mkdir()
        for file in ('recipe.json','poses.json'):shutil.copy2(src/file,dest/file)
        r=call(name,['audit',dest]);records[-1]['incorrectly_passed']=r.returncode==0
    dest=out/'foreign-directory';dest.mkdir()
    (dest/'manifest.json').write_text(json.dumps({'name':'Unrelated application','version':1}))
    (dest/'precious.txt').write_text('Synthetic foreign data. Must survive Pinjoint export.\n')
    before=digest_tree(dest)
    call('foreign-overwrite',['render',ROOT/'outputs/wave/recipe.json','--out',dest,'--fps','1','--formats','sheet','--force'])
    records[-1].update(before=before,after=digest_tree(dest),preserved=before==digest_tree(dest))
    (out/'results.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps([{'label':r['label'],'exit':r['exit'],'preserved':r.get('preserved')} for r in records],indent=2))
if __name__=='__main__':main()
