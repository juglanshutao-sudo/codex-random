"""Independent regression cases through the public CLI."""
from pathlib import Path
import json, re, hashlib, os, sys, subprocess, tempfile
from xml.etree import ElementTree as ET
from replay import settings, workspace

args = settings()
project = args.project_root
temporary = workspace()
try:
    import PyOpenColorIO as ocio
except ImportError:
    ocio = None
    print('SKIP OpenColorIO sidecar reads: PyOpenColorIO is unavailable.')
product = project
d = Path(temporary.name)
x = product.joinpath('examples/night-train.ccc').read_text()

def cli(*argv):
    r = subprocess.run([sys.executable, '-B', str(product / 'grade_parcel.py'), *map(str, argv)], capture_output=True, text=True)
    print(argv[0], r.returncode, r.stderr.strip() or (r.stdout.strip() if len(r.stdout) < 300 else 'json emitted'))
    return r

def read(path):
    try:
        c = ocio.CDLTransform.CreateFromFile(str(path), '')
        return (tuple(c.getSlope()), c.getSat())
    except Exception as e:
        return type(e).__name__ + ' ' + str(e)
csv = d / 'edits.csv'
csv.write_text('shot,grade_id\r\nTake_77,platform/cool\r\nTake_78,cabin/warm\r\nTake_79,platform/cool\r\n', encoding='utf-8-sig')
for prefix in [False, True]:
    ccc = d / ('prefix.ccc' if prefix else 'default.ccc')
    out = d / ccc.stem
    doc = x
    if prefix:
        doc = re.sub('<(/?)([A-Z][a-zA-Z]+)([\\s>])', '<\\1asc:\\2\\3', doc).replace(' xmlns=', ' xmlns:asc=')
    ccc.write_text(doc)
    a = cli('audit', csv, ccc, '--json')
    p = cli('pack', csv, ccc, out)
    assert a.returncode == 0 and p.returncode == 0, (a.stderr, p.stderr)
    assert a.stdout == (out / 'manifest.json').read_text()
    manifest = json.loads(a.stdout)
    for item in manifest['assignments']:
        path = out / item['file']
        tree = ET.parse(path)
        assert tree.getroot().get('id') == item['grade_id']
        assert item['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
        expected = ((0.91, 1.03, 1.14), 0.83) if item['grade_id'] == 'platform/cool' else ((1.125, 1.01, 0.89), 1.08)
        assert tuple(map(float, tree.getroot().find('.//{*}Slope').text.split())) == expected[0]
        if ocio:
            result = read(path)
            assert result == expected, (item['file'], result, expected)
            print(item['file'], tree.getroot().tag, 'OpenColorIO', result)
    if ocio:
        print('Source CCC reader outcome (diagnostic only):', read(ccc))
bad = d / 'bad.csv'
bad.write_text('shot,grade_id\nTake_77,cabin/warm\nTAKE_77,platform/cool\n')
q = d / 'should-not-publish'
assert cli('pack', bad, ccc, q).returncode == 1 and (not q.exists())
if ocio:
    print('OpenColorIO', ocio.__version__)
