from pathlib import Path
import subprocess,sys,time,datetime,json,hashlib
P=Path(__file__).resolve().parents[3]
E=P/'docs/reviews/creative-v3-evidence'
C=E/'clean-checkout'; O=E/'final-cli-01';O.mkdir(exist_ok=True)
records=[]
def dump(path,x):path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def run(name,args,expected):
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.perf_counter()
 r=subprocess.run(args,cwd=C,text=True,capture_output=True)
 (O/(name+'.stdout.txt')).write_text(r.stdout);(O/(name+'.stderr.txt')).write_text(r.stderr)
 z={'name':name,'command':args,'cwd':str(C),'started_at_utc':start,'duration_seconds':time.perf_counter()-t,'exit_code':r.returncode,'expected_exit_code':expected,'stdout':str((O/(name+'.stdout.txt')).relative_to(P)),'stderr':str((O/(name+'.stderr.txt')).relative_to(P))}
 records.append(z);dump(O/'commands.json',records);print(name,r.returncode,round(z['duration_seconds'],3),flush=True)
 assert r.returncode==expected,(name,r.returncode,r.stderr[-1000:])
def snapshot(root):
 return {str(x.relative_to(root)):{'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in sorted(root.rglob('*')) if x.is_file()}
study=json.loads((C/'recipes/transport-study-v3.json').read_text());study['transport_cfl']=0.63
changed=O/'changed-study.json';dump(changed,study)
before=snapshot(C/'outputs/v3')
run('different-study-existing-target-rejected',[sys.executable,'-m','tidal','compare-transport','--study',str(changed),'--output','outputs/v3','--segment-budget','0'],2)
after=snapshot(C/'outputs/v3');assert before==after
run('actual-verify-comparison-cli',[sys.executable,'-m','tidal','verify-comparison','--output','outputs/v3'],0)
dump(O/'result.json',{'different_study_rejected_without_changing_existing_output':before==after,'different_study':study,'before_after_inventory':before,'actual_readme_verification_cli_passed':True})
print('P16 final CLI group complete',flush=True)
