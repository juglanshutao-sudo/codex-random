"""Portable replay of the /root/p13 final-review probe. Run from the project root."""
import os
if not __debug__:
    raise SystemExit("Run Python with assertions enabled.")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
from pathlib import Path
from itertools import product
import subprocess,json,tempfile,sys
def run(*args,expect=0):
    rc=subprocess.run([sys.executable,'goban.py',*map(str,args)],capture_output=True)
    assert rc.returncode==expect,(args,rc.stderr)
    return rc.stdout
def decoded_text(raw):
    i=0; out=[]
    while i < len(raw):
        escaped=raw[i]==92
        if escaped: i+=1
        c=raw[i]
        if c in (13,10):
            i+=1
            if i<len(raw) and raw[i] in (13,10) and raw[i]!=c: i+=1
            if not escaped: out.append('\n')
        else:
            out.append(' ' if c in (9,11,12) else chr(c))
            i+=1
    return ''.join(out)
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td);sgf=tmp/'case.sgf';export=tmp/'line.sgf'
    tokens=[b'\r',b'\n',b'\r\n',b'\n\r',b'\\\r',b'\\\r\n',b'\\\n',b'\t',b'\v',b'\\]',b'\\\\']
    raw=[b'a'+b''.join(ts)+b'b' for ts in product(tokens,repeat=3)]
    raw.extend([b'a\r\n\rb',b'a\n\\\r\n\rb'])
    sgf.write_bytes(b''.join(b'(;FF[4]GN['+s+b']C['+s+b'])' for s in raw))
    games=json.loads(run('audit',sgf))['games']
    assert len(games)==len(raw)
    for s,game in zip(raw,games):
        val=decoded_text(s); props=game[0]['properties']
        assert props['C']==[val] and props['GN']==[val.replace('\n',' ')],(s,val,props)
    print('text property pairs',len(raw),'edge values',games[-2][0]['properties'],games[-1][0]['properties'])
    props=b'GN[First\r\n\rsecond]PB[John\tD]PW[W\\\n\rap]C[a\tb\nc\\\r\nd]GC[x\ny]'
    sgf.write_bytes(b'(;FF[4]GM[1]SZ[3]'+props+b';B[aa](;W[ab])(;W[ba])(;W[aa];B[cc]))')
    game=json.loads(run('audit',sgf,expect=1))['games'][0]
    assert [n['status'] for n in game]==['ok','ok','ok','ok','occupied','blocked']
    run('extract',sgf,export,'--at','1')
    assert props in export.read_bytes()
    line=json.loads(run('audit',export))['games'][0]
    assert line[-1]['board']==['X..','O..','...'] and line[0]['properties']==game[0]['properties']
    for left,right in [('#2','#3'),('#3','#3'),('1','2'),('2','1')]:
        result=json.loads(run('compare',sgf,'--at',left,'--with',right))
        a,b=[game[result[k]['node']-1] for k in ['left','right']]
        pa=[list(r) for r in a['board']]
        for change in result['changed_points']:
            col,row=[ord(c)-97 for c in change['point']]
            assert pa[row][col]==change['left'];pa[row][col]=change['right']
        assert [''.join(r) for r in pa]==b['board']
    run('compare',sgf,'--at','1','--with','#6',expect=2)
    print('branch extraction and directed comparison passed')
