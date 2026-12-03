"""Compile with the independent Gregorio executable and check its interpreted score."""
import argparse
import json
import re
import subprocess
from pathlib import Path

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--out',type=Path,required=True)
out=parser.parse_args().out.resolve()
out.mkdir(parents=True,exist_ok=True)
def run(argv):
    return subprocess.run(argv,cwd=out,text=True,capture_output=True,check=True)
node=run(['node',str(root/'tests/gabc.mjs'),str(out)])
(out/'roundtrip.json').write_text(node.stdout)
version=run(['gregorio','--version']).stdout.splitlines()[0]
cases=[]
for name in ['two-clefs','morning-300','morning-440','morning-680']:
    logs=[]
    for mode,ext in [('dump','dump'),('gtex','gtex')]:
        result=run(['gregorio','-W','-F',mode,'-o',f'{name}.{ext}',f'{name}.gabc'])
        assert not result.stderr.strip(),result.stderr
        logs.append(result.returncode)
    dump=(out/f'{name}.dump').read_text()
    gtex=(out/f'{name}.gtex').read_text()
    notes=re.findall(r'^ {9}pitch\s+([a-m])$',dump,re.M)
    guides=re.findall(r'^ {5}pitch\s+([a-m])$',dump,re.M)
    shapes=re.findall(r'glyph_type\s+\d+ \((G_[A-Z]+)\)',dump)
    written=[int(x) for x in re.findall(r'\\GreCustos\{(\d+)\}',gtex)]
    breaks=gtex.count(r'\GreNewLine')
    assert breaks==len(guides) and len(written)==breaks
    # In GregorioTeX, a..m are encoded as 3..15. Match the real emitted custos.
    assert written==[ord(c)-ord('a')+3 for c in guides]
    if name=='two-clefs':
        assert notes==list('fge gfe'.replace(' ','')) and guides==['h']
        assert shapes==['G_PODATUS','G_PUNCTUM','G_FLEXA','G_PUNCTUM']
        assert '(c2)' in dump and '(f3)' in dump
        assert written==[10] and r'\GreChangeClef{f}{3}' in gtex
    else:
        assert ''.join(notes)=='fghgfg hijihj ihgghij i hgf'.replace(' ','')
        assert len(shapes)==15 and len(notes)==23
    cases.append(dict(name=name,notes=''.join(notes),glyphs=shapes,guides=guides,gregoriotex_custos=written,breaks=breaks,exit=logs))
print(json.dumps(dict(engine=version,compiled=cases),indent=2))
