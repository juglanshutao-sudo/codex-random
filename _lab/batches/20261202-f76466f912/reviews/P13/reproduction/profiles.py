import json,pathlib,subprocess,sys,tempfile
root=pathlib.Path(sys.argv[1]).resolve()
def run(*tokens):
 return subprocess.run([sys.executable,'-B',*tokens],cwd=root,text=True,capture_output=True)
with tempfile.TemporaryDirectory() as tmp:
    path=pathlib.Path(tmp,'forged.json')
    for version,expected in [('freshword/1','word'),('unsupported/version','format')]:
        path.write_text(json.dumps(dict(format=version,result='different',word=[['scan','x']]*3)))
        for cmd in [('freshword.py','replay'),('check.py',)]:
            r=run(*cmd,'examples/left.json','examples/right.json',str(path))
            print(cmd,version,r.returncode,r.stderr.strip());assert r.returncode==2
    path.write_text(json.dumps([['scan','x']]*3))
    r=run('freshword.py','replay','examples/left.json','examples/right.json',str(path))
    assert r.returncode==0 and json.loads(r.stdout)['left']['accept']==json.loads(r.stdout)['right']['accept']
    print('bare session accepted for replay')
for cert,left,right in [('v3-tradeoff','tradeoff-left','tradeoff-right'),('v3-three-names','left','right')]:
    r=run('check.py',f'examples/{left}.json',f'examples/{right}.json',f'evidence/{cert}.json')
    assert r.returncode==0;print(cert,r.stdout.strip())
