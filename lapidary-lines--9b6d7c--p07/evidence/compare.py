"""Recompute inspectable paired cases against direct text extraction."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ('tail', '<supplied reason="lost">In</supplied>comparabilis', '◇comparabilis', '[In]comparabilis'),
    ('adjacent', '<w><supplied reason="lost">diui</supplied></w> <name><supplied reason="lost">Tra</supplied>iani</name>',
     '◇iani', '[diui Tra]iani'),
    ('known gap', '<gap unit="character" reason="lost" quantity="3"/>', '⟨lost 3 char⟩', '⟨lost 3 char⟩'),
    ('expansion', '<expan>co<ex>n</ex>s<ex>uli</ex></expan>', 'cos', 'co(n)s(uli)'),
    ('plain control', 'PORTVS', 'PORTVS', 'PORTVS'),
]

writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
writer.writerow(['case','target_surface','flat_text','actual_surface','target_editor','actual_editor','flat_surface_matches','both_projections_match'])
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for i, (name, fragment, surface, editor) in enumerate(CASES):
        src = folder / f'{i}.xml'
        src.write_text('<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body><div type="edition">'
                       f'<ab><lb n="1"/>{fragment}</ab></div></body></text></TEI>')
        flat = ''.join(ET.fromstring('<ab>'+fragment+'</ab>').itertext())
        dest = folder / str(i)
        subprocess.run([sys.executable, str(ROOT / 'lapidary.py'), str(src), '--out', str(dest)],
                       capture_output=True, check=True)
        # Fixed column boundaries from this plain ASCII header; all case text
        # here has display width 1 per codepoint.
        header, line = (dest / 'proof.txt').read_text().splitlines()
        boundary = header.index('EDITOR')
        actual_surface = line[header.index('SURFACE'):boundary].strip()
        actual_editor = line[boundary:].strip()
        both = (actual_surface, actual_editor) == (surface, editor)
        writer.writerow([name,surface,flat,actual_surface,editor,actual_editor,int(flat == surface),int(both)])
        assert both, name
