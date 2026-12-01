from pathlib import Path
import sys, subprocess, json, tempfile, zipfile, math
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
def run(file, bed, *extra):
    return subprocess.run([sys.executable,str(root/'tray_survey.py'),str(file),'--bed',*map(str,bed),'--json',*extra],capture_output=True,text=True)
core="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
rels="http://schemas.openxmlformats.org/package/2006/relationships"
start="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
points=[(0,0,0),(1,0,0),(0,2,0),(0,0,3)]
verts=''.join(f'<vertex x="{x}" y="{y}" z="{z}"/>' for x,y,z in points)
faces=''.join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in [(0,2,1),(0,1,3),(0,3,2),(1,2,3)])
model=f'<model xmlns="{core}" xml:lang="en-US" unit="inch"><resources><object id="1"><mesh><vertices>{verts}</vertices><triangles>{faces}</triangles></mesh></object><object id="2"><components><component objectid="1" transform="1 0 0 0 1 0 0 0 1 1 0 0"/><component objectid="1" transform="1 0 0 0 1 0 0 0 1 -1 0 0"/></components></object></resources><build><item objectid="2" transform="0 1 0 -1 0 0 0 0 1 4 3 1"/></build></model>'
def save(path, xml):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('_rels/.rels',f'<Relationships xmlns="{rels}"><Relationship Id="r1" Type="{start}" Target="/3D/scene.model"/></Relationships>')
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('3D/scene.model',xml)
td=tempfile.TemporaryDirectory()
path=Path(td.name)/'fixture.3mf'
save(path, model)
fit=[50.8,50.8,25.4,101.6,127,101.6]
res=run(path,fit)
assert res.returncode==0,res.stderr
actual=json.loads(res.stdout)['instances']
for dx, inst in zip([1,-1],actual,strict=True):
    world=[((4-y)*25.4,(3+x+dx)*25.4,(1+z)*25.4) for x,y,z in points]
    expected=[[f(p) for p in zip(*world)] for f in (min,max)]
    assert all(math.isclose(a,b,abs_tol=1e-10) for aa,bb in zip(inst['bounds_mm'],expected) for a,b in zip(aa,bb))
    print('inch transformed',expected)
outside=run(path,[*fit[:4],126,*fit[5:]])
assert outside.returncode==1
witness=json.loads(outside.stdout)['instances'][0]['violations']
print('reduced bed',witness)
assert witness[0]['vertex']==1 and witness[0]['face']=='y_max' and math.isclose(witness[0]['excess_mm'],1.0)
for y, tol in [('126.9','0.1'), ('126.99','0.01')]:
    proc=run(path,[*fit[:4],y,*fit[5:]],'--tolerance',tol)
    print('inclusive boundary',y,'+',tol,'= 127', 'exit',proc.returncode)
    if proc.returncode:
        print(json.loads(proc.stdout)['instances'][0]['violations'])
save(path,model.replace('<object id="1">','<object id="1" type="other">'))
res=run(path,fit)
print('prohibited built object type other: exit',res.returncode)
save(path,'<?xml version="1.0" encoding="x-made-up"?>'+model)
res=run(path,fit)
print('bad encoding: exit',res.returncode,'traceback', 'Traceback' in res.stderr)
save(path,model.replace('unit="inch"','unit="yard"'))
res=run(path,fit)
assert res.returncode==2 and 'unit' in res.stderr
print('unknown unit:',res.returncode,res.stderr.strip())
res=run(root/'samples/multiple_cylinders.3mf',[0,0,0,60,41,20])
r=json.loads(res.stdout)
assert res.returncode==1 and len(r['instances'])==6 and r['outside_instances']==2
print('consortium sample',r['status'],r['outside_instances'],'/',len(r['instances']))
