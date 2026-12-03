import json, pathlib, subprocess, sys, tempfile
root=pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    d=pathlib.Path(d)
    center='A、B'
    leaves=['-c','Z\u2028D','无','quote"','slash\\']
    alone='isolate\u2029name'
    data={'vertices':[center,*leaves,alone],'edges':[[center,x] for x in leaves]}
    (d/'g').write_text(json.dumps(data))
    def call(*args,rc=0):
        result=subprocess.run([sys.executable,'-B',str(root/'odd_islands.py'),*args],cwd=d,capture_output=True,text=True)
        assert result.returncode==rc,result
        return result.stdout
    (d/'c').write_text(call('solve','g'))
    text=call('explain','g','c')
    assert '\u2028' not in text and '\u2029' not in text
    for x in [center,*leaves,alone]:
        report=call('cover','g','c','--',x)
        (d/'r').write_text(report)
        adjudicated=json.loads(call('verify-cover','g','r','--',x))
        assert adjudicated['pairs']==1 and adjudicated['person']==x
        assert adjudicated['outcome']==('isolated' if x==alone else 'covered')
        if x in leaves:assert adjudicated['partner']==center
    # Reuse a genuine isolation certificate against a graph with an added edge.
    data['edges'].append([center,alone]);(d/'g').write_text(json.dumps(data))
    call('verify-cover','g','r','--',alone,rc=2)
    print('7 named participants, including a delimiter, leading dash, two Unicode separators, quotes, backslash and 无 all bound correctly; changed original graph rejected')
