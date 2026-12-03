"""Cross-check exported primary-axis channel spans against raw FITS cards at 80-digit precision."""
import hashlib
import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D, getcontext
from pathlib import Path
getcontext().prec=80
app=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/"input.json"
    for n,header,examples in [('3c353',sys.argv[2],[[1,3,6,11],[11,6,3,1]]),('hi4pi',sys.argv[3],[[217,218,223,229],[229,223,218,217]])]:
        src=Path(header).resolve()
        raw=src.read_bytes()
        if src.suffix=='.hdr':
            cards=raw.decode('ascii').splitlines()
        else:
            cards=[]
            for off in range(0,len(raw),80):
                card=raw[off:off+80].decode('ascii')
                if card.strip()=='END':break
                cards.append(card)
            raw=raw[:((off+80+2879)//2880)*2880]
        head={c[:8].strip():c[10:].split('/')[0].strip().strip("'").strip() for c in cards if c[8:10]=='= '}
        def edge(k):
            x=D(head['CRVAL3'])+(D(k)+D('.5')-D(head['CRPIX3']))*D(head['CDELT3'])
            if n=='hi4pi':return D(head['RESTFRQ'])*(1-x/D('299792458'))
            return x
        for endpts in examples:
            doc=json.loads((app/f'examples/{n}-fits.json').read_text())
            doc['fits']={'file':str(src),'edge_indices':endpts}
            path.write_text(json.dumps(doc))
            output=subprocess.check_output([sys.executable,str(app/'line_window.py'),str(path),'--json'])
            report=json.loads(output,parse_float=D)
            assert report['provenance']['header_sha256']==hashlib.sha256(raw).hexdigest()
            obs=[]
            for row,a,b in zip(report['channels'],endpts,endpts[1:]):
                assert row['native_channels_1_based']==[min(a,b)+1,max(a,b)]
                errors=[abs(D(measured)-wanted) for measured,wanted in zip(sorted(row['hz']),sorted([edge(a),edge(b)]))]
                assert max(errors)<D('1e-50')
                obs.append((row['native_channels_1_based'],str(max(errors))))
            print(n,endpts,'one-based spans and abs Hz errors:',obs)
