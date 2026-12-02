from pathlib import Path
import subprocess,sys,json,hashlib,xml.etree.ElementTree as ET,tempfile
project=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(parents=True,exist_ok=True)
def run(*args):
    return subprocess.check_output([sys.executable,'-B',str(project/'press_trace.py'),*map(str,args)],text=True)
for name,path in [('original',project/'examples/exchange.json'),('repair',project/'examples/exchange-reblocked.json')]:
    print(run('compile',path,out/name).strip(),run('rehearse',path,'--count','3.5').strip())
    r=json.loads((out/name/'report.json').read_text())
    print(r['transitions'][0]['pairs'][0])
def trial(name,start,end,wp):
    path=out/(name+'.json')
    doc={'format':'press-trace/1','title':'Waymark','stage_m':[8,6],'clearance_m':0.2,'cast':['A','B','C'],
         'pictures':[{'name':'Edge','count':start,'positions':{'A':[0,2],'B':[7,5],'C':[7,5]},'via':{'A':[[wp,2,4]]}},
                     {'name':'Far edge','count':end,'positions':{'A':[4,2],'B':[7,5],'C':[7,5]}}]}
    path.write_text(json.dumps(doc));run('compile',path,out/name)
    p=out/name/'plate-001.svg'
    print(name,hashlib.sha256(p.read_bytes()).hexdigest(),[x.text.strip() for x in ET.parse(p).iter() if x.text and 'COUNT' in x.text])
    return (p.read_bytes(),json.loads(run('rehearse',path,'--count',str(wp))))
a=trial('waypoint-2',0,8,2); b=trial('waypoint-6',0,8,6)
print('identical plates for counts 2 and 6:',a[0]==b[0])
for name in ['waypoint-2','waypoint-6']:
 print('at count two',name,run('rehearse',out/(name+'.json'),'--count','2').strip())
trial('large-count',100000,100001,100000.5)
