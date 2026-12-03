import json, pathlib, random, subprocess, sys, tempfile
root=pathlib.Path(sys.argv[1]).resolve()
example=root/'examples/reverse-twelve.json'
data=json.loads(example.read_text())
with tempfile.TemporaryDirectory() as d:
    proof=pathlib.Path(d)/'proof'
    def run(cmd,par,*args):
        result=subprocess.run([sys.executable,'-B',str(root/'sieve.py'),cmd,str(example),par,str(proof),*map(str,args)],capture_output=True,text=True)
        assert result.returncode==0,result
        return json.loads(result.stdout)
    row=run('solve','--save','--steps',0)
    cursor=0;state=data['points'][:];rng=random.Random(315)
    backward=0;steps=0;pages=0
    while cursor<int(row['word_length']):
        # For check, the third positional arg is a chain; call without solve's --save.
        ret=subprocess.run([sys.executable,'-B',str(root/'sieve.py'),'check',str(example),str(proof),'--offset',str(cursor),'--steps',str(rng.randint(1,43))],capture_output=True,text=True)
        assert ret.returncode==0,ret
        r=json.loads(ret.stdout)
        assert r['start_images']==state and int(r['page_start'])==cursor
        for step in r['steps']:
            mapping=dict(zip(data['points'],data['moves'][step['move']]))
            if step['direction']==-1:
                backward+=1
                mapping={v:k for k,v in mapping.items()}
            state=[mapping[x] for x in state]
            assert step['images']==state
            steps+=1
        pages+=1
        cursor=int(r['next_offset'])
    assert state==data['target'] and backward and cursor==steps==694 and r['playback_complete']
    print(f'{pages} variable-size checked pages; independently applied {steps} named-origin moves ({backward} inverse) to target')
