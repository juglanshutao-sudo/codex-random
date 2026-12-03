import tempfile,subprocess,shutil,pathlib,sys,plistlib,json
proj=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp); cmd=[sys.executable,'-B',str(proj/'glifmatch.py')]
 fixture=t/'sample';shutil.copytree(proj/'samples',fixture)
 for p,n in [('Regular.ufo',1000),('Bold.ufo',2048)]:
  f=fixture/p/'fontinfo.plist';info=plistlib.loads(f.read_bytes());info['unitsPerEm']=n;f.write_bytes(plistlib.dumps(info))
 args=['--designspace',str(fixture/'Study.designspace'),'--glyph','B']
 def run(extra):
  r=subprocess.run(cmd+extra,capture_output=True,text=True);return r.returncode,(r.stderr or r.stdout).strip().splitlines()[-1]
 patch=t/'patch.json'
 print('Analyze mismatched UPM',run(['analyze',*args,'-o',str(patch)]))
 if patch.exists():
  print('Patch status',json.loads(patch.read_text())['status'])
  print('Write unscaled midpoint',run(['apply',*args,'--patch',str(patch),'-o',str(t/'out')]))
 patch.write_text('[]')
 print('Invalid top-level patch',run(['apply',*args,'--patch',str(patch),'-o',str(t/'out2')]))
