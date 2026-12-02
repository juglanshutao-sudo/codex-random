import copy
import json
from pathlib import Path
import subprocess
import sys
root=Path(sys.argv[1])
project=[sys.executable,'-B',str(root/'hemisphere.py')]
path=Path('certificate.json')
def cmd(args, expected, input=None):
    p=subprocess.run(project+list(map(str,args)),input=input,text=True,capture_output=True)
    assert p.returncode==expected and 'Traceback' not in p.stderr, (args,p.returncode,p.stderr)
    return p
def fresh(mesh):
    return json.loads(cmd([mesh,'--json'],0).stdout)
def check(label,mesh,report,code,extra=()):
    path.write_text(json.dumps(report))
    p=cmd([mesh,'--verify',path,'--json',*extra],code)
    print(label, p.returncode, p.stderr.strip() or p.stdout.strip().replace('\n',''))
    if code==0:
        assert json.loads(p.stdout)['verified'] is True
    return p

# Reuse only the completed independent generators and topological checks from V1.
exec(Path('audit.py').read_text().split("bad='v 1_0")[0])
for token in ['1_0','1e','+NaN']:
    obj=f'v {token} 0 0\nv 0 1 0\nv 0 0 1\nf -3 -2 -1\n'
    cmd(['-','--format','obj'],2,obj)
for token in ['+.5E-1','-2.','1e+400']:
    obj=f'v {token} 0 0\nv 0 1 0\nv 0 0 1\nf -3 -2 -1\n'
    cmd(['-','--format','obj','--require','manifold'],0,obj)
for dimension in [2,3,4]:
    for v in [str(10**400),'1e+500','2.5e-800']:
        coords=','.join([v]+['0']*(dimension-1))
        body='{"vertices":['+','.join(['['+coords+']']*3)+'],"faces":[[0,1,2]]}'
        cmd(['-','--format','json','--require','manifold'],0,body)
print('P16-S1/S2: 3 invalid OBJ forms rejected; 3 valid OBJ forms and 9 JSON profiles accepted.')
# Reopen original report, check allowed global flips and OBJ row mapping.
old=json.loads((root/'evidence/szilassi-report.json').read_text())
mesh=root/'examples/szilassi.obj'
check('V1 Szilassi report on V3 source mesh',mesh,old,0,('--require','closed-orientable'))
alt=copy.deepcopy(old)
c=alt['components'][0]
c['flip_faces']=sorted(set(c['face_ids'])-set(c['flip_faces']))
check('global reversal',mesh,alt,0)
obj=mesh.read_text()
source=Path('edit.obj')
source.write_text('\n'.join('v 999 99 9' if row.startswith('v ') else row for row in obj.splitlines())+'\n')
check('coordinates moved',source,old,0)
source.write_text('# new provenance row\n'+obj)
check('OBJ line provenance changed',source,old,1)
changed=copy.deepcopy(old)
changed['components'][0]['flip_faces']=[2]
check('one invalid reversal',mesh,changed,1)
for name,faces in [('double',double),('holes',holes),('klein',tiled(7,6,True))]:
    mesh=Path(name+'.json')
    mesh.write_text(json.dumps(faces))
    report=fresh(mesh)
    check(name+' native',mesh,report,0)
    c=report['components'][0]
    if name=='double':
        c['chi']+=1
        check(name+' chi corrupted',mesh,report,1)
    elif name=='holes':
        loops=c['boundary_loops']
        c['boundary_loops']=[loop[1:-1]+loop[:2] for loop in reversed([q[::-1] for q in loops])]
        check('all loops reversed, reordered, rotated',mesh,report,0)
        c['boundary_loops'].pop()
        check('omitted boundary',mesh,report,1)
    else:
        cy=c['conflict_cycle']
        c['conflict_cycle']=[dict(step, **{'from':step['to'],'to':step['from']}) for step in reversed(cy)]
        check('whole conflict walk reversed',mesh,report,0)
        c['conflict_cycle'][0]['xor']^=1
        check('parity invalid',mesh,report,1)
mesh=Path('mixed.json')
mesh.write_text(json.dumps({'vertex_count':600,'faces':[[0,1,2],[0,3,4],[0,5,6],[50,51,52]]}))
mixed=fresh(mesh)
check('mixed invalid and valid',mesh,mixed,0)
check('correct certificate fails declared manifold gate',mesh,mixed,1,('--require','manifold'))
for field,val in [('F',True),('bad_vertices',[]),('edge_connected_sheets',[[0,1,2]])]:
    false=copy.deepcopy(mixed);false['components'][0][field]=val
    check('mixed false '+field,mesh,false,1)
mixed['unused_vertex_ranges']=[]
check('false sparse provenance',mesh,mixed,1)
