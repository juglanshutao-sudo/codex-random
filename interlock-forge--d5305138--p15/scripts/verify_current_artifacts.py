"""Read all saved V3 frontiers and fully decode the two retained V1 films."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from interlock_forge import __version__
from interlock_forge.model import write_json
from interlock_forge.search import SearchSession


def main():
    out=ROOT/'evidence/v3';snapshots=[]
    for path in sorted((out/'run').rglob('*.gz')):
        before=hashlib.sha256(path.read_bytes()).hexdigest();session=SearchSession.load(path)
        if hashlib.sha256(path.read_bytes()).hexdigest()!=before:raise ValueError('read-only load changed checkpoint')
        snapshots.append({'path':str(path.relative_to(ROOT)),'sha256':before,'work_units':session.work_units,'phase':session.phase,'node_counts':[len(t.nodes) for t in session.tasks],'input_unchanged':True})
    films=[]
    for slug in ('paired-slide','changed-key'):
        movie=ROOT/'media'/slug/'assembly.mp4';command=['ffmpeg','-hide_banner','-v','error','-i',str(movie),'-f','null','-'];run=subprocess.run(command,capture_output=True,text=True,timeout=60)
        (out/('decode-retained-'+slug+'.txt')).write_text('COMMAND: '+json.dumps(command)+'\n'+run.stdout+run.stderr)
        if run.returncode:raise ValueError('retained movie full decode failed: '+slug)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(movie)],text=True));video=next(s for s in probe['streams'] if s['codec_type']=='video');timeline=json.loads((movie.parent/'timeline.json').read_text())
        if int(video['nb_frames'])!=timeline['frames']:raise ValueError('retained movie frame count differs from timeline')
        films.append({'path':str(movie.relative_to(ROOT)),'sha256':hashlib.sha256(movie.read_bytes()).hexdigest(),'full_decode_exit_code':run.returncode,'frames':int(video['nb_frames']),'duration_seconds':float(video['duration']),'size':[video['width'],video['height']]})
    binding=json.loads((out/'history-binding.json').read_text());old=ROOT/binding['historical_manifest'];unchanged=hashlib.sha256(old.read_bytes()).hexdigest()==binding['sha256']
    if not unchanged:raise ValueError('historical manifest was modified')
    write_json(out/'current-artifact-check.json',{'version':__version__,'checkpoint_count':len(snapshots),'snapshots':snapshots,'retained_films':films,'historical_manifest_unchanged':True,'scope':'current checkpoint invariants and full video decoding; no independent review verdict'})
    print(len(snapshots),'current checkpoints read and validated without mutation; two retained films fully decoded; historical manifest unchanged.')


if __name__=='__main__':main()
