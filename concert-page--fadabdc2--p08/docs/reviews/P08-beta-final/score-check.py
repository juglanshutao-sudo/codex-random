import csv,io,sys,subprocess,tempfile,zipfile
from fractions import Fraction
from pathlib import Path
from xml.etree import ElementTree as ET
p=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    def ledger(file,kind):
        out=tmp/(file.stem+'-'+kind+'.csv')
        with out.open('w') as f:
            subprocess.run([sys.executable,'-B',str(p/'concert_page.py'),str(file),*(['--changes'] if kind=='changes' else [])],stdout=f,check=True)
        with out.open() as f: return list(csv.DictReader(f))
    expected={'C4':('0','C4','C3','below'),'D4':('1','D4','D3','below'),'E4':('0','E4','E3','below'),'F4':('3/2','Eb4','Eb5','above')}
    compares=[]
    for layout in ['first-voice','second-voice']:
        root=ET.parse(p/'docs/reviews/P08-beta'/(layout+'.musicxml')).getroot()
        first,second=root.findall('part/measure')
        tr=ET.SubElement(first.find('attributes'),'transpose')
        ET.SubElement(tr,'chromatic').text='0';ET.SubElement(tr,'double')
        ET.SubElement(second.find('attributes/transpose'),'double',above='yes')
        file=tmp/(layout+'.xml');ET.ElementTree(root).write(file)
        zipped=tmp/(layout+'.mxl')
        with zipfile.ZipFile(zipped,'w',zipfile.ZIP_DEFLATED) as z:
            z.writestr('META-INF/container.xml','<container><rootfiles><rootfile full-path="scores/main.xml"/></rootfiles></container>')
            z.write(file,'scores/main.xml')
        xs=ledger(file,'notes');cs=ledger(file,'changes')
        assert ledger(zipped,'notes')==xs and ledger(zipped,'changes')==cs
        lookup={c['source']:c for c in cs}
        observed={}
        for x in xs:
            decl=lookup[x['source']]
            assert Fraction(x['double_semitone_C4_60'])-Fraction(x['semitone_C4_60'])=={'above':12,'below':-12}[decl['double_direction']]
            if x['measure']=='2':
                observed[x['written']]=(x['quarter_onset'],x['concert'],x['double_concert'],decl['double_direction'])
        assert observed==expected
        compares.append(observed)
    assert compares[0]==compares[1]
    print('2 divisions layouts × XML/MXL; all note onsets, principal and companion pitches and source-ID joins matched:',compares[0])
