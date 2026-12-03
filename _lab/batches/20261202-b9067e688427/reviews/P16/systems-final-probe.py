import copy, json, pathlib, subprocess, sys, tempfile
root=pathlib.Path(sys.argv[1]).resolve()
def call(file,*args,stdin=None):
    return subprocess.run([sys.executable,'-B',str(root/file),*map(str,args)],input=stdin,text=True,capture_output=True)
with tempfile.TemporaryDirectory() as d:
    case=pathlib.Path(d)/'input.json'
    data=dict(initial=['-9007199254741003','1152921504606846977','0'],coefficients=['-19','-1','2'],modulus='1152921504606846979',index='93')
    case.write_text(json.dumps(data))
    r=call('far.py',case,'--exact-json','--trace')
    assert r.returncode==0
    raw=json.loads(r.stdout)
    assert call('replay.py',case,'-',stdin=json.dumps(raw)).returncode==0
    for key,val,expected in [('bit',True,'round 2.bit'),('index','35','round 2.index'),('q',['1','0'],'round 2.q')]:
        bad=copy.deepcopy(raw);bad['trace'][1][key]=val
        out=call('replay.py',case,'-',stdin=json.dumps(bad))
        assert out.returncode==1 and expected in out.stderr and not out.stdout
        print(out.stderr.strip())
    data['index']='94';case.write_text(json.dumps(data))
    wrong=call('replay.py',case,'-',stdin=json.dumps(raw))
    assert wrong.returncode==1 and 'report.index' in wrong.stderr
    print('Genuine exact-wire replay accepted; boolean/integer, wrong cursor, polynomial width and independent external index mutations were rejected.')
