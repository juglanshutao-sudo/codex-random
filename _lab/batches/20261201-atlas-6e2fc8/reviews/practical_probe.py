from pathlib import Path
import shutil, tempfile, subprocess, json
import xml.etree.ElementTree as ET
root=Path.cwd()
with tempfile.TemporaryDirectory() as scratch:
    t=Path(scratch); p=next(root.glob('*--p05')); shutil.copytree(p/'examples/river',t/'news')
    ns='{http://www.loc.gov/METS/}'
    f=t/'news/issue.xml'
    doc=ET.parse(f); article=doc.find(".//*[@ID='ferry']")
    for child in list(article): article.remove(child)
    def ref(parent,block):
        fptr=ET.SubElement(parent,ns+'fptr'); ET.SubElement(fptr,ns+'area',FILEID='OCR_A',BEGIN=block)
    ref(article,'bell')
    sub=ET.SubElement(article,ns+'div',ID='aside',TYPE='CAPTION');ref(sub,'market-block')
    ref(article,'lead')
    doc.write(f,encoding='utf-8')
    proc=subprocess.run(['python3','-B',str(p/'relay.py'),'extract',str(f),'ferry','--out',str(t/'out')],capture_output=True)
    out=json.loads((t/'out/article.json').read_text())
    print('P05 interleaved fptr/div/fptr, exit',proc.returncode,'expected bell,market-block,lead; observed',[x['region'] for s in out['segments'] for x in s['parts']])
    p=next(root.glob('*--p06')); shutil.copytree(p/'examples',t/'speech')
    mf=t/'speech/harbour.json'; d=json.loads(mf.read_text())
    doc=ET.parse(t/'speech/jetty.eaf');h=doc.find('HEADER');ET.SubElement(h,'PROPERTY',NAME='session-note').text='Original notation conventions';doc.write(t/'speech/jetty.eaf',encoding='utf-8')
    d['segments'][1].update({'in':80000,'out':85000});mf.write_text(json.dumps(d))
    proc=subprocess.run(['python3','-B',str(p/'splice.py'),str(mf),str(t/'merged')],capture_output=True)
    print('P06 valid and empty excerpts, exit',proc.returncode,'output:',proc.stdout.decode().strip().split(' → ')[0])
    m=json.loads((t/'merged/mapping.json').read_text());print('P06 declared segments',len(m['segments']),'segments with annotations',sorted(set(x['segment'] for x in m['annotations'])),'session-note preserved',any('Original notation conventions' in f.read_text() for f in (t/'merged').iterdir()))
