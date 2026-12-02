"""Independent print geometry and saved-packet probe. Run with the P07 root as argv[1]."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

root = Path(sys.argv[1]).resolve()
out = Path(tempfile.mkdtemp(prefix='quire-review-'))
source = json.loads((root/'examples/cabinet.json').read_text())
title, folio = 'MS ' + 'M'*43, 'W'*12
source['object'] = title
source['quires'][0]['leaves'][0]['folio'] = folio
fixture = out/'english.json'
fixture.write_text(json.dumps(source))

def cli(*args, expected=0):
    process = subprocess.run([sys.executable, '-B', str(root/'quire.py'), *map(str,args)], capture_output=True, text=True)
    assert process.returncode == expected, (args, process.stderr, process.returncode)
    return process.stdout

packet = out/'packet'
cli('export', fixture, packet)
saved = packet/'input.json'
assert json.loads(saved.read_text()) == source
assert folio in cli('locate', saved, '--folio', folio)
assert not json.loads(cli('locate', saved, '--folio', 'no-such-leaf', expected=1))['hits']
cli('export', saved, packet, expected=2)
assert len(list(csv.DictReader((packet/'sheets.csv').open()))) == 3
svg = ET.parse(packet/'q001-01.svg')
ns = {'s':'http://www.w3.org/2000/svg'}
for name, value in [('wide-title', title), ('wide-folio', folio)]:
    [window] = [w for w in svg.findall('.//s:svg', ns) if w.findtext('s:title',namespaces=ns) == value]
    text = window.find('s:text',ns)
    assert text.text.endswith('…')
    text.set('id', name)
ET.register_namespace('', ns['s'])
measure = out/'measure.svg'; svg.write(measure, encoding='utf-8',xml_declaration=True)
cmd = ['inkscape',str(measure)]
boxes = {row[0]: [float(v) for v in row[1:]] for row in csv.reader(subprocess.check_output(cmd+['--query-all'], text=True).splitlines())}
for field, limit_mm in [('wide-title',196), ('wide-folio',141)]:
    x, y, width, height = boxes[field]; limit = limit_mm*96/25.4
    assert x + width < limit, (field, x, width,limit)
    print(field, 'ink-right-px', x+width, 'limit-px', limit)
subprocess.run(cmd+['--export-width=800','--export-filename='+str(out/'plate.png')], check=True)
print(out/'plate.png')
