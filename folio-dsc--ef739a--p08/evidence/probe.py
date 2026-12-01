"""Regenerate the three-page producer sample and a byte-indexing counterexample."""
from pathlib import Path
import hashlib
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
env = {**os.environ, 'TZ': 'UTC', 'SOURCE_DATE_EPOCH': '946684800'}
with tempfile.TemporaryDirectory() as job:
    pdf = Path(job, 'plates.pdf')
    subprocess.run(['gs', '-q', '-dSAFER', '-dNOPAUSE', '-dBATCH', '-sDEVICE=pdfwrite',
                    '-dOmitInfoDate', '-sOutputFile=' + str(pdf),
                    str(ROOT / 'examples/plates.ps')], check=True, env=env)
    info = subprocess.check_output(['pdfinfo', str(pdf)], env=env, text=True)
    print('PDF oracle:', next(x for x in info.splitlines() if x.startswith('Pages:')))
    output = ROOT / 'examples/poppler.ps'
    subprocess.run(['pdftops', '-level2', str(pdf), str(output)], check=True, env=env)
    raw = output.read_bytes()
    print(next(x.decode() for x in raw.splitlines() if x.startswith(b'%%Creator:')))
    print('Ghostscript', subprocess.check_output(['gs', '--version'], text=True).strip())
    print('poppler.ps', len(raw), 'bytes, SHA256', hashlib.sha256(raw).hexdigest())
    print('Poppler markers', [(m.start(), m.group().decode()) for m in re.finditer(rb'^%%Page:.*', raw, re.M)])
    payload = b'%%Page: binary-decoy 92\r\n'
    block = (b'%%BeginDocument: inset.eps\n%%Page: inset 91\n%%Trailer\n%%EOF\n%%EndDocument\n'
             + f'%%BeginBinary: {len(payload)}\n'.encode() + payload + b'%%EndBinary\n'
             + b'%%BeginData: 1 ASCII Lines\n%%Page: line-decoy 93\n%%EndData\n')
    insertion = re.search(rb'^%%Page:.* 2$', raw, re.M).start()
    marked = raw[:insertion] + block + raw[insertion:]
    marked = re.sub(rb'^%%Pages: 3$', b'%%Pages: (atend)', marked, count=1, flags=re.M)
    trailer = marked.rindex(b'%%Trailer\n')
    marked = marked[:trailer] + marked[trailer:].replace(b'%%Trailer\n', b'%%Trailer\n%%Pages: 3\n', 1)
    (ROOT / 'examples/marked.ps').write_bytes(marked)
    print('marked.ps', len(marked), 'bytes, SHA256', hashlib.sha256(marked).hexdigest())
    print('Line-only scanner', len(re.findall(rb'^%%Page:', marked, re.M)), 'page markers')
