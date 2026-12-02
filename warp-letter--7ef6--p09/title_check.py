"""Render supported long titles, inspect their actual glyph bounds and reopen."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
from xml.etree import ElementTree as ET
from warp import DEFAULT, NS
from verify import cli


def check(dest):
    results=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for key,phrase in [('latin','W'*64),('cjk','月舟'*32),('mixed','W月M舟'*16)]:
            spec=dict(DEFAULT,phrase=phrase,groups=['W','月','M','舟'])
            f=tmp/f'{key}.json'
            f.write_text(json.dumps(spec))
            out=tmp/key
            cli('build',f,out)
            svg=out/'plate.svg'
            lines=ET.parse(svg).findall(f'{{{NS}}}text')
            assert ''.join(e.text for e in lines if e.get('id','').startswith('name-line-'))==phrase
            dest.mkdir(exist_ok=True,parents=True)
            subprocess.run(['inkscape',str(svg),'-w','800','-o',str(dest/f'title-{key}.png')],check=True,capture_output=True)
            raw=subprocess.run(['inkscape',str(svg),'--query-all'],check=True,capture_output=True,text=True).stdout
            bounds=[]
            for row in raw.splitlines():
                if row.startswith('name-line-'):
                    x,y,w,h=map(float,row.split(',')[1:])
                    assert 32<=x and x+w<=760 and 62<y and y+h<146,(key,row)
                    bounds.append([x,y,w,h])
            assert bounds
            reopened=tmp/f'{key}-again'
            cli('reopen',svg,reopened)
            assert all(f.read_bytes()==(reopened/f.name).read_bytes() for f in out.iterdir())
            results.append(dict(script=key,glyph_bounds=bounds,reopened=True))
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    check(parser.parse_args().directory)
