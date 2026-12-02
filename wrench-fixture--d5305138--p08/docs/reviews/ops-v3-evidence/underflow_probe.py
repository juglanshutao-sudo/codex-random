"""Independent accepted-input timeout reproducer; bounded subprocesses only."""
from pathlib import Path
from datetime import datetime,timezone
import json,subprocess,sys,os,time
E=Path(__file__).resolve().parent;P=E.parents[2]
records=[]
for power in (100,200,300):
    raw=dict(schema_version=1,name=f'Tiny finite capacity {power}',units=dict(position='m',force='N',moment='N*m'),
        contacts=[dict(id='single',position=[0,0],normal=[1,0],mu=0,normal_cap=10.0**(-power))],
        load_cases=[dict(id='zero',wrench=[0,0,0])])
    inp=E/f'tiny-cap-{power}.json';inp.write_text(json.dumps(raw,indent=2)+'\n')
    argv=[sys.executable,'-m','wrench_fixture','refine',str(inp),'--budget','1','--tolerance','0','--no-render','--out',str(E/f'tiny-cap-{power}-out')]
    started=datetime.now(timezone.utc).isoformat();clock=time.perf_counter()
    process=subprocess.Popen(argv,cwd=E,env=dict(os.environ,PYTHONPATH=str(P)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    timeout=False
    try:out,err=process.communicate(timeout=4)
    except subprocess.TimeoutExpired:
        timeout=True;process.kill();out,err=process.communicate()
    records.append(dict(input=raw,argv=argv,cwd=str(E),environment_override={'PYTHONPATH':str(P)},started=started,
        ended=datetime.now(timezone.utc).isoformat(),wall_seconds=time.perf_counter()-clock,exit_code=process.returncode,
        reviewer_killed_after_4s=timeout,stdout=out,stderr=err))
    (E/'underflow-commands.json').write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps([dict(cap=x['input']['contacts'][0]['normal_cap'],exit=x['exit_code'],timeout=x['reviewer_killed_after_4s'],seconds=x['wall_seconds']) for x in records],indent=2))
