"""Portable replay of the /root/p13 final-review probe. Run from the project root."""
import os
if not __debug__:
    raise SystemExit("Run Python with assertions enabled.")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
import json,subprocess,sys
from pathlib import Path
root=Path.cwd()
import tempfile
with tempfile.TemporaryDirectory() as folder:
    tmp=Path(folder)
    def run(cnf,*args,expect=0):
        p=subprocess.run([sys.executable,'grid_probate.py',str(cnf),*map(str,args)],cwd=root,capture_output=True)
        assert p.returncode==expect,(p.stderr,p.stdout[:80])
        return p.stdout
    checks=traces=0
    for path in sorted((root/'samples').glob('*.puz')):
        raw=path.read_bytes()
        offsets=[t for i in range(len(raw)) for t in ('--offset',i)]
        dest=tmp/(path.name+'.json')
        run(path,'--json','-o',dest,*offsets)
        report=json.loads(dest.read_text())
        traces+=len(report['offset_traces'])
        for test in report['checks']:
            explicit=[]
            for item in test['regions']:
                explicit+=report['byte_regions'][item] if isinstance(item,str) else [item]
            assert explicit==test['resolved_ranges']
            value=0; parts=[]
            for start,end in explicit:parts.extend(range(start,end))
            for byte in (raw[i] for i in parts):
                rotated=value//2+(0x8000 if value%2 else 0)
                value=(rotated+byte)%0x10000
            assert value==test['stored']==test['computed']
            for row in report['offset_traces']:
                offset=row['offset']; name=test['name']
                assert (name in row['checksum_inputs'])==(offset in parts)
                assert (name in row['checksum_storage'])==(offset in test['storage_offsets'])
            checks+=1
        for f in (f for f in report['fields'] if f['role']=='clue'):
            clue0=report['offset_traces'][f['offset']]; last=report['offset_traces'][f['nul']]
            assert len(last['clue_slots'])==1 and last['clue_slots']==clue0['clue_slots']
            assert not last['checksum_inputs'] and 'masked.text' in clue0['checksum_inputs']
        run(path,'--offset',len(raw),expect=2)
    original=root/'samples/corner-1.3.puz'
    for i,expected in [(98,{'masked.text','global'}),(18,{'CIB'}),(245,{'GEXT@236'})]:
        data=bytearray(original.read_bytes()); data[i]^=1
        damaged=tmp/f'damaged-{i}.puz'; damaged.write_bytes(data)
        report=json.loads(run(damaged,'--json','--offset',i,expect=1))
        failed={item['name'] for item in report['checks'] if not item['ok']}
        assert failed==expected and len(report['slots'])==6
        print(i,sorted(failed),report['offset_traces'])
    print('checks',checks,'offset traces',traces)
