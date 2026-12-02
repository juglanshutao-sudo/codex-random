import json,tempfile,sys,subprocess,shlex
from pathlib import Path

def fits(kind,x,y,mode='Slow'):
    cards=[('SIMPLE','T'),('BITPIX','16'),('NAXIS','2'),('NAXIS1','4'),('NAXIS2','3'),('INSTRUME',"'Mini'"),('XBINNING','1'),('YBINNING','1'),('GAIN','42'),('OFFSET','3'),('EXPTIME','60'),('CCD-TEMP','-7'),('IMAGETYP',repr(kind)),('READMODE',repr(mode)),('XORGSUBF',str(x))]
    if y is not None: cards.append(('YORGSUBF',str(y)))
    header=''.join((f'{k:8}= '+v).ljust(80) for k,v in cards)+'END'.ljust(80)
    return header.encode().ljust(2880,b' ')+bytes(2880)
with tempfile.TemporaryDirectory() as d:
    t=Path(d); l=t/'lights'; m=t/'masters'; l.mkdir();m.mkdir()
    (l/'science.fits').write_bytes(fits('LIGHT',25,42))
    for name,args in [('ok',(25,42)),('shift',(24,42)),('missing',(25,None)),('mode',(25,42,'Fast'))]:
        (m/(name+'.fits')).write_bytes(fits('MASTER DARK',*args))
    for src in ['sample/profile.json','examples/windowed-profile.json']:
        p=json.loads(Path(src).read_text()); p['required']=['dark']; (t/'profile.json').write_text(json.dumps(p))
        cmd=[sys.executable,'-B','calframe.py','--lights',str(l),'--masters',str(m),'--profile',str(t/'profile.json'),'--format','json']
        result=subprocess.run(cmd,capture_output=True,text=True)
        print('$',shlex.join(cmd),src,'exit',result.returncode)
        assert result.returncode==0,result.stderr
        row=json.loads(result.stdout)['lights'][0]['masters']['dark']
        by={Path(c['master']).stem:(c['state'],[r['field'] for r in c['reasons']]) for c in row['candidates']}
        print(row['state'],[Path(k).stem for k in row['best']],by)
        if src.startswith('sample'): assert row['state']=='tie' and len(row['best'])==4
        else: assert row['state']=='assigned' and by=={'ok':('compatible',[]),'shift':('mismatch',['roi_x']),'mode':('mismatch',['readout_mode']),'missing':('unknown',['roi_y'])}
