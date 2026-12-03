from pathlib import Path
import json,math,subprocess,sys
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
def call(args,db='mix.sqlite',plain=False):
 cmd=[sys.executable,'mixwater.py','--book',str(out/db)]+([] if plain else ['--json'])+list(map(str,args))
 r=subprocess.run(cmd,capture_output=True,text=True,cwd=root,check=True)
 return r.stdout if plain else json.loads(r.stdout)
def conv(f,k):return f if k=='F' else (f-32)/1.8
def plan(unit,target,temps,supply=None,plain=False):
 args=['plan','summer-baguettes','--unit',unit,'--room',conv(temps[0],unit),'--flour',conv(temps[1],unit),'--preferment',conv(temps[2],unit),'--target',conv(target,unit)]
 if supply is not None:args+=['--available',*(conv(f,unit) for f in supply)]
 return call(args,plain=plain)
def write_json(name,x):(out/name).write_text(json.dumps(x,ensure_ascii=False,indent=2))
call(['import','examples/published.json'])
for u in ['F','C']:
 hot=plan(u,77,[90]*3);assert hot['liquid_water']['median_state']=='below_freezing' and hot['target_options']['status']=='supply_not_entered'
 assert math.isclose(hot['water'],conv(15,u),abs_tol=1e-7)
 h=plan(u,77,[90]*3,[60,70]);write_json('hot-'+u+'.json',h)
 assert h['target_options']['status']=='outside'
 got=h['target_options']['median_targets'];assert got['endpoint_included']==[True,True]
 assert all(math.isclose(a,conv(b,u),abs_tol=1e-7) for a,b in zip(got['limits'],[88.25,90.75]))
 for water,expected in [(31.75,'below_freezing'),(32,'freezing_point'),(32.25,'liquid'),(211.75,'liquid'),(212,'boiling_point'),(212.25,'above_boiling')]:
  ph=plan(u,(293+water)/4,[90]*3);assert ph['liquid_water']['median_state']==expected
 limited=plan(u,77,[90]*3,[20,32]);assert limited['target_options']['status']=='no_liquid_supply'
 r=plan(u,77,[90,66,67],[60,70]);assert r['target_options']['status']=='within' and math.isclose(r['water'],conv(62,u),abs_tol=1e-7)
 ticket=plan(u,77,[90]*3,[60,70],True);assert '普通液态水无法执行' in ticket and '建议用水' not in ticket
 (out/('hot-'+u+'.txt')).write_text(ticket)
 print(u, 'hot-kitchen theoretical',h['water'],'supply limits',h['target_options']['water']['limits'],'attainable target',got['limits'],'revised required water',r['water'],'six phase boundaries passed')
bk=call(['export']);write_json('backup.json',bk);call(['import',str(out/'backup.json')],db='restored.sqlite');assert bk==call(['export'],db='restored.sqlite')
print('Native export and fresh-database restore equal.')
