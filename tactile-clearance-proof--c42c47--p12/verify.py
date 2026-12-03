from pathlib import Path
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from proof import analyze
with TemporaryDirectory() as tmp:
    path=Path(tmp)/'scaled.svg'
    root=ET.parse('examples/before.svg').getroot()
    root.set('viewBox','0 0 930 960')
    for e in root:
        for k in ['cx','cy','r','x1','y1','x2','y2','stroke-width']:
            if k in e.attrib:e.set(k,str(float(e.get(k))*10))
    ET.SubElement(root,'{http://www.w3.org/2000/svg}path',{'id':'contour','d':'M0 0L5 0'})
    ET.ElementTree(root).write(path)
    original=analyze(Path('examples/before.svg'))[-1]
    _,_,_,manual,scaled=analyze(path)
    assert len(scaled)==len(original)
    assert max(abs(x['gap_mm']-y['gap_mm']) for x,y in zip(original,scaled))<1e-10
    assert len(manual)==1 and 'contour' in manual[0]
    print('10× viewBox invariance OK for',len(scaled),'pairs;',manual)
    for name,expected in [('before',4),('after',0)]:
        rows=analyze(Path(f'examples/{name}.svg'))[-1]
        assert sum(r['below'] for r in rows)==expected
        print(name,[(r['ids'],round(r['gap_mm'],4)) for r in rows if r['below']])
