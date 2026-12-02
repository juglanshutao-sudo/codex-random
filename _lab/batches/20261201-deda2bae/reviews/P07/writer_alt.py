from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from xml.etree import ElementTree as E
import json,sys,subprocess
src=Path(sys.argv[1]).resolve()
soffice=sys.argv[2]
with TemporaryDirectory() as t:
    d=Path(t); path=d/'altered.odt'
    with ZipFile(src/'examples/tab-stops.odt') as zin,ZipFile(path,'w') as zout:
        for i in zin.infolist():
            blob=zin.read(i)
            if i.filename=='content.xml': blob=blob.replace(b'style:position="3cm"',b'style:position="3.5cm"')
            zout.writestr(i,blob)
    r=json.loads(subprocess.check_output([sys.executable,str(src/'style_descent.py'),'inspect',str(path),'2','--json']))
    print('declared', r['properties']['style:paragraph-properties/style:tab-stops'][-1])
    subprocess.run([soffice,'--headless','-env:UserInstallation='+(d/'profile').as_uri(),'--convert-to','pdf','--outdir',str(d),str(path)],check=True)
    xml=E.fromstring(subprocess.check_output(['pdftotext','-bbox',str(d/'altered.pdf'),'-']))
    start={w.text:float(w.get('xMin')) for w in xml.iter() if w.tag.endswith('}word')}
    cm=(start['REPLACED']-start['B'])*2.54/72
    assert abs(cm-3.5)<0.02
    print('reopened PDF offset',round(cm,3),'cm')
