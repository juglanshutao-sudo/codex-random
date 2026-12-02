"""Independent final-workflow acceptance cases through the public CLI."""
from pathlib import Path
import hashlib, json, subprocess, sys, shutil, tempfile, xml.etree.ElementTree as ET
from replay import settings, workspace

args = settings()
project = args.project_root
temporary = workspace()
root = project
app = root / 'grade_parcel.py'
x = root / 'examples'
d = Path(temporary.name)
parcel = d / 'parcel'

def cli(*args, status=0):
    r = subprocess.run([sys.executable, '-B', str(app), *map(str, args)], capture_output=True, text=True)
    print(args[0], r.returncode, r.stderr.strip() or r.stdout.strip())
    assert r.returncode == status, (args, r.stderr, r.stdout)
csv = d / 'night.csv'
ccc = d / 'read.ccc'
csv.write_text('shot,grade_id\nFF1,cabin/warm\nCC2,platform/cool\nFF3,cabin/warm\n')
shutil.copyfile(x / 'night-train.ccc', ccc)
cli('pack', csv, ccc, parcel)
cli('verify', parcel)
cli('verify', parcel, '--sources', csv, ccc)
mf = parcel / 'manifest.json'
data = json.loads(mf.read_bytes())
wc = parcel / 'CC2.cc'
orig = wc.read_bytes()
wc.write_bytes(orig.replace(b'0.910', b'0.900'))
cli('verify', parcel, status=1)
entry = data['assignments'][1]
entry['values']['Slope'][0] = '0.900'
entry['sha256'] = hashlib.sha256(wc.read_bytes()).hexdigest()
mf.write_text(json.dumps(data))
cli('verify', parcel)
cli('verify', parcel, '--sources', csv, ccc, status=1)
extra = parcel / 'unused.cc'
extra.write_text('')
cli('verify', parcel, status=1)
extra.unlink()
print('source-independent vs source-backed detection confirmed')
try:
    import PyOpenColorIO as ocio
except ImportError:
    ocio = None
    print('SKIP CPU pixel comparison: PyOpenColorIO is unavailable.')
p = d / 'single.ccc'
p.write_text('<a:ColorCorrectionCollection xmlns:a="urn:ASC:CDL:v1.01" xmlns:v="urn:notes"><a:ColorCorrection id="N"><a:SOPNode><a:Slope>1 1 1</a:Slope><a:Offset>0.1 0.1 0.1</a:Offset><a:Power>1 1 1</a:Power></a:SOPNode><a:SatNode><a:Saturation>1</a:Saturation></a:SatNode><v:Memo>review</v:Memo></a:ColorCorrection></a:ColorCorrectionCollection>')
sel = d / 'one.csv'
sel.write_text('shot,grade_id\nTAKE01,N\n')
alt = d / 'single'
cli('pack', sel, p, alt)
cli('verify', alt, '--sources', sel, p)
side = alt / 'TAKE01.cc'
assert ET.parse(side).getroot().find('{urn:notes}Memo').text == 'review'
if not ocio:
    print('Receipt and vendor metadata checks completed.')
    raise SystemExit(0)
t = ocio.CDLTransform.CreateFromFile(str(side), '')
cpu = ocio.Config.CreateRaw().getProcessor(t).getDefaultCPUProcessor()
res = cpu.applyRGB([0.2, 0.5, 0.8])
assert max((abs(a - b) for a, b in zip(res, [0.3, 0.6, 0.9]))) < 1e-05
print('independent +0.1 per-channel adjustment ->', list(res))
