"""Exercise actual CLI editing, persistence, range export and exact recipe replay."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[1]

def main():
    log=[]
    with tempfile.TemporaryDirectory(prefix='pinjoint-workflow-') as td:
        td=Path(td)
        def call(*arguments,expected=0):
            command=[sys.executable,'-m','pinjoint',*map(str,arguments)]
            r=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
            log.append({'command':' '.join(command),'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr})
            if r.returncode!=expected:raise RuntimeError(log[-1])
        a=td/'draft.json';b=td/'gesture.json';c=td/'stage.json'
        call('init',a,'--template','wave')
        call('key',a,'--track','right_arm','--time',2.5,'--value',1.0,2.8,'--curve','smoother','--out',b)
        call('stage',b,'--palette','blueprint','--backdrop','plain','--grain',.1,'--title','A newly authored greeting','--out',c)
        call('render',c,'--out',td/'export','--start',1,'--end',3,'--formats','svg,sheet')
        call('replay',td/'export','--out',td/'replay')
        exact=(td/'export'/'poses.json').read_bytes()==(td/'replay'/'poses.json').read_bytes()
        svg=(td/'export'/'representative.svg').read_bytes()==(td/'replay'/'representative.svg').read_bytes()
        if not exact or not svg:raise AssertionError('Reopened recipe changed output')
        call('key',a,'--track','right_arm','--time',99,'--value',1,2,'--out',td/'invalid.json',expected=2)
        call('key-delete',a,'--track','root','--time',0,'--out',td/'invalid.json',expected=2)
        call('render',a,'--out',td,'--formats','sheet','--force',expected=2)
        summary={'exact_pose_replay':exact,'exact_svg_replay':svg,'exported_frames':json.loads((td/'export'/'manifest.json').read_text())['frame_count'],'input_preserved':json.loads(a.read_text())['title']=='01 / A greeting through the window','commands':log}
        # Normalize temporary paths to keep evidence compact and portable.
        text=json.dumps(summary,indent=2).replace(str(td),'<temporary-workspace>')+'\n'
        (ROOT/'evidence'/'workflow-v1.json').write_text(text)
        print(json.dumps({k:v for k,v in summary.items() if k!='commands'},indent=2))
if __name__=='__main__':main()
