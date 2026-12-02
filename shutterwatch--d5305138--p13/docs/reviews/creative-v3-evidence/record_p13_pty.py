from pathlib import Path
import json,re,hashlib,unicodedata,datetime
P=Path(__file__).resolve().parents[3];E=P/'docs/reviews/creative-v3-evidence';O=E/'manual-pty'
records=[];allframes=[]
def width(s):return sum(2 if unicodedata.east_asian_width(c) in ('W','F') else 0 if unicodedata.combining(c) else 1 for c in s)
for name in ['raw.ans','reopened-raw.ans','cooperative-raw.ans','replay-watch-raw.ans']:
 p=O/name;raw=p.read_text();lines=raw.splitlines();start=lines[0];done=next(x for x in reversed(lines) if x.startswith('Script done on'))
 assert 'COMMAND_EXIT_CODE="0"' in done
 a=re.search(r'Script started on (.*?) \[',start).group(1);b=re.search(r'Script done on (.*?) \[',done).group(1);a_dt=datetime.datetime.fromisoformat(a);b_dt=datetime.datetime.fromisoformat(b)
 frames=[]
 for part in raw.split('\x1b[2J\x1b[H')[1:]:
  clean=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',part).replace('\r','');ls=clean.splitlines();end=next((i+1 for i,x in enumerate(ls) if x.startswith('WASD/箭头移动') or x.startswith('回放 ')),None)
  assert end is not None
  frame=ls[:end];assert len(frame)<=40 and max(map(width,frame))<=80,(name,len(frame),max(map(width,frame)))
  text='\n'.join(frame);frames.append({'lines':len(frame),'maximum_display_columns':max(map(width,frame)),'state_header':next(x for x in frame if x.startswith('t ')),'sha256':hashlib.sha256(text.encode()).hexdigest()});allframes.append(text)
 records.append({'raw':str(p.relative_to(P)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'script_command_header':start,'script_exit_footer':done,'started_at_utc':a_dt.astimezone(datetime.timezone.utc).isoformat(),'seconds':(b_dt-a_dt).total_seconds(),'exit_code':0,'frame_checks':frames})
watch=records[-1]['frame_checks'];assert len(watch)==3 and watch[0]['sha256']==watch[2]['sha256'] and watch[0]['sha256']!=watch[1]['sha256']
obs=json.loads((O/'cooperative-pty-observations.json').read_text());replay=json.loads((O/'cooperative-replay.json').read_text())['payload'];assert replay['final_digest']==obs['final_digest']
(O/'raw-pty-index.json').write_text(json.dumps({'real_processes':records,'independent_unicode_width_check':True,'all_rendered_frames_fit_80_by_40':True,'watch_45_to_46_to_45_exact_return':True,'saved_digest_still_matches_record_before_watch':True,'scope':'Normal game/replay frame budget only; long help/intel intentionally scroll. Actual text was observed by reviewer through live tool PTY. Not a screenshot/pixel rendering claim.'},ensure_ascii=False,indent=2)+'\n')
(O/'actually-observed-frame-excerpts.txt').write_text('\n\n--- next observed frame ---\n\n'.join([allframes[0],next(x for x in allframes if 't 013' in x and '灯已熄灭' in x),next(x for x in allframes if 't 027 | captured' in x),next(x for x in allframes if 't 163' in x),next(x for x in allframes if 't 165' in x)]))
print('Four actual PTY processes exited0; frame45→46→45 returned exactly; all ordinary frames fit80×40')
