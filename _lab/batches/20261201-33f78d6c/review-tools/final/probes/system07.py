from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import json, sys, subprocess
d=Path.cwd()
src=next(d.glob('*p07'))
def report(path,*opts):
    p=subprocess.run([sys.executable,'-B',src/'spine_walk.py',path,*opts],capture_output=True,text=True)
    return p.returncode, json.loads(p.stdout) if '--json' in opts else p.stdout
for f,expected in [('p07-pic.epub','Bibliography in pictures'),('p07-heading.epub','BIBLIOGRAPHY')]:
    code,r=report(d/f,'--json')
    assert code==0 and r['summary']['toc']==r['summary']['reachable']==22 and r['renditions'][0]['toc'][1]['label']==expected
    code,text=report(d/f,'--entry','2')
    assert code==0 and expected in text and 'np-315' in text and 'ol/li[1] > ol/li[1]' in text
    print(f,22,expected)
source=src/'examples/childrens-literature.epub'
output=d/'p07-v3-twins.epub'
with ZipFile(source) as z, ZipFile(output,'w') as dest:
    for entry in z.infolist():
        data=z.read(entry)
        if entry.filename=='EPUB/nav.xhtml':
            for start, result in [(b'I. The Rabbi and the Diadem',b'Plate <img alt="IX" src="images/cover.png"/> (reprint)'),(b'II. Friendship',b'Plate <img alt="IX" src="images/cover.png"/> (reprint)'),(b's04.xhtml#pgepubid99002',b's04.xhtml#lost-id')]:
                assert data.count(start)==1
                data=data.replace(start,result)
            nav=ET.fromstring(data)
        dest.writestr(entry,data)
code,r=report(output,'--json')
g=r['renditions'][0]
assert code==1 and len(g['issues'])==1
html='{http://www.w3.org/1999/xhtml}'
toc=nav.find('.//'+html+'nav')
checked=0
for t in g['toc']:
    parent=toc
    for n in t['list_path']:
        parent=parent.find(html+'ol').findall(html+'li')[n-1]
    assert parent.find(html+'a').get('href')==t['href'] and parent.get('id')==t['source_id']
    checked+=1
assert checked==22
for i in (5,6):
    t=g['toc'][i-1]
    assert t['label']=='Plate IX (reprint)' and 'Abram S. Isaacs' in t['breadcrumb']
    code,out=report(output,'--entry',str(i))
    assert code==1 and ('MISSING_ID' in out)==(i==6) and 'Plate IX (reprint)' in out
    print(i,t['list_path'],t['href'],t['state'],('MISSING_ID' in out))
print('Independent XML locator roundtrips',checked)
for name,expected in [('p07-roundtrip-broken.epub',1),('p07-roundtrip-fixed.epub',0)]:
    code,text=report(d/name,'--entry','2')
    assert code==expected and ('MISSING_ID' in text)==(expected==1)
    print('original damaged and repaired',name,code)
