"""Run from the archived P06 project directory."""
import json, subprocess, tempfile, sys, shlex, shutil
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
    t=Path(d)
    lights=t/'lights'; lights.mkdir()
    common=Path('sample/masters/common')
    original=Path('sample/lights/night-1/L001.fits').read_bytes()
    (lights/'independent.fits').write_bytes(original)
    # CFITSIO-backed regeneration of independent data is unnecessary here: duplicate the same nominal light.
    (lights/'other-fit.fits').write_bytes(original)
    def scan(name,more=()):
        cmd=[sys.executable,'-B','calframe.py','--lights',str(lights),'--masters',str(common),'--profile','sample/profile.json','--format','json',*more]
        p=subprocess.run(cmd,capture_output=True,text=True)
        print('$',shlex.join(cmd), '\ncase',name,'exit',p.returncode)
        if p.stderr: print(p.stderr)
        if not p.stdout: return None
        r=json.loads(p.stdout)
        print('summary',r['summary'],'needs',[(n['kind'],len(n['lights'])) for n in r['needs']],'problems',r['input_problems'])
        return r
    assert scan('baseline')['summary']['covered']==2
    # Force one independent acquisition requirement via detector mismatch in both valid lights.
    print('input metadata',[(k,v['value']) for k,v in scan('facts')['inventory'][0]['facts'].items()])
    for f in lights.iterdir():
        f.write_bytes(original.replace(b"'CCD-A/West'",b"'CCD-Z/West'"))
    mismatch=scan('two other-detector lights')
    assert sorted((g['kind'],len(g['lights'])) for g in mismatch['needs'])==[('bias',2),('dark',2),('flat',2)]
    assert not mismatch['input_problems']
    for f in lights.iterdir():
        f.write_bytes(original)
    assert b'SIMPLE  = ' == original[:10]
    (lights/'bad.fits').write_bytes(original[:8]+b'  '+original[10:])
    mixed=scan('mixed malformed SIMPLE')
    assert mixed and mixed['summary']['covered']==2 and not mixed['summary']['ready'] and len(mixed['input_problems'])==1, 'expected completed partial audit'
