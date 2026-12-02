from pathlib import Path
import csv,json,math,subprocess,hashlib
from xml.etree import ElementTree as ET
import numpy as np
from PIL import Image
E=Path(__file__).parent

def read(path):return list(csv.DictReader(path.open()))
matched=[]
for folder,source in [('escape',Path('evidence/escape')),('legacy-study',Path('evidence/study')),('escape-cli',Path('evidence/escape-cli'))]:
    for p in source.rglob('*'):
        if not p.is_file() or p.suffix=='.mp4':continue
        rel=p.relative_to(source);q=E/folder/rel
        assert q.exists() and q.read_bytes()==p.read_bytes(),str(q)
        matched.append(str(q.relative_to(E)))
selected=json.loads((E/'legacy-study/selected.json').read_text());assert selected=={'pinv':[0.,.14],'fixed-dls':[.008,.14],'adaptive-dls':[.025,.05]}
summary=read(E/'escape/summary.csv');assert len(summary)==30
recomputed=[]
for s in summary:
    folder=E/'escape'/s['case'];rows=read(folder/f"{s['method']}-{s['mode']}.csv")
    dt=json.loads((folder/'arm.json').read_text())['dt']
    errors=np.array([float(r['error_m']) for r in rows]);vel=np.array([[float(r[f'vel{j}']) for j in (1,2,3)] for r in rows])
    q=np.array([[float(r[f'q{j}']) for j in (1,2,3)] for r in rows]);acc=np.diff(np.vstack([np.zeros((1,3)),vel]),axis=0)/dt
    expected=dict(rms_m=float(np.sqrt(np.mean(errors**2))),final_m=float(errors[-1]),peak_velocity=float(abs(vel).max()),
                  peak_rad_s2=float(abs(acc).max()),executed_rad=float(np.linalg.norm(vel,axis=1).sum()*dt),base_svd=len(rows),
                  budget_exhausted_steps=sum(r['decision']=='budget_exhausted' for r in rows))
    for key in ('stationary','attempts','skips','probe_fk','comparison_fk','extra_svd','rejected','accepted'):
        expected[key]=sum(int(r[key]) for r in rows)
    length=sum(float(r['reference_distance_m']) for r in rows)
    expected['travel_ratio']=sum(float(r['distance_m']) for r in rows)/length if length else None
    expected['saturated_fraction']=sum(int(r['saturated']) for r in rows)/len(rows)
    for key,value in expected.items():
        if value is None:assert s[key]==''
        else:assert math.isclose(value,float(s[key]),rel_tol=3e-14,abs_tol=2e-15),(key,value,s[key])
    for r,a in zip(rows,acc):np.testing.assert_allclose([float(r[f'acc{j}']) for j in (1,2,3)],a,atol=1e-14,rtol=1e-14)
    if s['case']=='known' and s['mode']=='poll':
        assert expected['final_m']<.025 and expected['accepted']==1 and expected['probe_fk']==6 and expected['comparison_fk']==1
    recomputed.append(dict(case=s['case'],method=s['method'],mode=s['mode'],**expected,maximum_error_m=float(errors.max())))
# Paired ordinary trajectories really coincide in all physical/control columns.
for method in ('pinv','fixed-dls','adaptive-dls'):
    a=read(E/f'escape/ordinary/{method}-observe.csv');b=read(E/f'escape/ordinary/{method}-poll.csv')
    assert a==b
# CLI JSONL candidate payload and selected action match CSV event data.
trace=read(E/'escape-cli/trace.csv');events=[json.loads(v) for v in (E/'escape-cli/events.jsonl').read_text().splitlines()]
active=[r for r in trace if int(r['stationary'])];assert len(events)==len(active)==1
for e,r in zip(events,active):
    assert e['candidates']==json.loads(r['candidates_json'])
    for key in ('t','direction','budget_left','current_distance','chosen_distance','baseline_distance'):
        assert e[key]==float(r[key])
    assert e['decision']==r['decision']
small=read(E/'small-inward-cli/trace.csv');assert len(small)==20 and all(all(float(r[f'q{j}'])==0 for j in (1,2,3)) for r in small)
assert not (E/'invalid-policy-output').exists()

def framedata(path,label):
    run=subprocess.run(['ffmpeg','-v','error','-i',str(path),'-f','framemd5','-'],capture_output=True,text=True,check=True)
    (E/f'{label}.framemd5.txt').write_text(run.stdout)
    return [r.split(',')[-1].strip() for r in run.stdout.splitlines() if r and not r.startswith('#')]
old=framedata(Path('evidence/escape-cli/replay.mp4'),'production-v3');new=framedata(E/'escape-cli/replay.mp4','replayed-v3')
assert old==new and len(new)==20 and len(set(new))==20
meta=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(E/'escape-cli/replay.mp4')],capture_output=True,text=True,check=True)
(E/'replayed-v3-video-metadata.json').write_text(meta.stdout);stream=json.loads(meta.stdout)['streams'][0]
assert stream['nb_frames']=='20' and stream['duration']=='1.000000' and stream['avg_frame_rate']=='20/1'
subprocess.run(['ffmpeg','-v','error','-i',str(E/'escape-cli/replay.mp4'),'-vf','select=eq(n\\,19)','-frames:v','1',str(E/'replayed-v3-final.png')],capture_output=True,text=True,check=True)
root=ET.parse(E/'escape-cli/replay.svg').getroot();anims=[n for n in root.iter() if n.tag.endswith('animate')]
assert len(anims)==1 and len(anims[0].attrib['values'].split(';'))==21 and anims[0].attrib['dur']=='1s'
restoration=json.loads((E/'v1-image-restoration.json').read_text())
for row in restoration['records']:
    p=Path(row['destination']);assert p.exists() and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
result=dict(byte_identical_artifact_count=len(matched),byte_identical_artifacts=matched,all_30_summaries_recomputed=True,
            original_calibration_winners_unchanged=True,ordinary_paired_traces_identical=True,
            new_cli_events_match_trace=True,small_inward_cli_zero_motion=True,invalid_policy_has_no_outputs=True,
            v3_video=dict(frames=20,distinct_frames=20,seconds=1,fps=20,all_decoded_frames_equal=True,svg_poses=21),
            restored_v1_images_checked=len(restoration['records']),records=recomputed)
(E/'replay-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('records','byte_identical_artifacts')},indent=2))
