"""Verify the checked-in example and independently index real pdftops output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ENV = {**os.environ, 'TZ': 'UTC', 'LC_ALL': 'C', 'SOURCE_DATE_EPOCH': '946684800'}


def with_decoys(raw):
    payload = b'%%Page: binary-decoy 92\r\n'
    block = (b'%%BeginDocument: inset.eps\n%%Page: inset 91\n%%Trailer\n%%EOF\n%%EndDocument\n'
             + f'%%BeginBinary: {len(payload)}\n'.encode() + payload + b'%%EndBinary\n'
             + b'%%BeginData: 1 ASCII Lines\n%%Page: line-decoy 93\n%%EndData\n')
    insertion = re.search(rb'^%%Page:.* 2$', raw, re.M).start()
    marked = raw[:insertion] + block + raw[insertion:]
    marked = re.sub(rb'^%%Pages: 3$', b'%%Pages: (atend)', marked, count=1, flags=re.M)
    trailer = marked.rindex(b'%%Trailer\n')
    return marked[:trailer] + marked[trailer:].replace(b'%%Trailer\n', b'%%Trailer\n%%Pages: 3\n', 1)


def verify(path, expected_count):
    raw = path.read_bytes()
    cmd = [sys.executable, str(ROOT / 'folio_dsc.py'), '--fingerprint', '--json', str(path)]
    report = json.loads(subprocess.check_output(cmd, env=ENV))
    pages = report['pages']
    assert report['complete'] and not report['diagnostics']
    assert report['declared_pages'] == len(pages) == expected_count
    for p in pages:
        fragment = raw[p['start']:p['end']]
        assert fragment.splitlines()[0] == f"%%Page: {p['label']} {p['ordinal']}".encode()
        assert hashlib.sha256(fragment).hexdigest() == p['sha256']
    print(path.name, len(raw), 'bytes, SHA256', hashlib.sha256(raw).hexdigest())
    print('  line-only', len(re.findall(rb'^%%Page:', raw, re.M)), 'indexed', len(pages),
          'starts', [p['start'] for p in pages])


def check_producer(directory):
    pdf = directory / 'plates.pdf'
    subprocess.run(['gs', '-q', '-dSAFER', '-dNOPAUSE', '-dBATCH', '-sDEVICE=pdfwrite',
                    '-dOmitInfoDate', '-sOutputFile=' + str(pdf),
                    str(ROOT / 'examples/plates.ps')], check=True, env=ENV)
    info = subprocess.check_output(['pdfinfo', str(pdf)], env=ENV, text=True)
    count = int(re.search(r'^Pages:\s+(\d+)$', info, re.M)[1])
    assert count == 3
    output = directory / 'poppler.ps'
    subprocess.run(['pdftops', '-level2', str(pdf), str(output)], check=True, env=ENV)
    raw = output.read_bytes()
    print('PDF oracle:', count, 'pages')
    print(next(x.decode() for x in raw.splitlines() if x.startswith(b'%%Creator:')))
    print('Ghostscript', subprocess.check_output(['gs', '--version'], text=True).strip())
    marked = directory / 'marked.ps'
    marked.write_bytes(with_decoys(raw))
    print('Generated temporarily by external tools:')
    verify(output, count)
    verify(marked, count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep-generated', type=Path, metavar='NEW_DIRECTORY',
                        help='create a new directory to retain the external PDF and PS for inspection')
    args = parser.parse_args()
    authored = ROOT / 'examples/plates.ps'
    marked = ROOT / 'examples/marked.ps'
    assert marked.read_bytes() == with_decoys(authored.read_bytes())
    print('Authored distribution examples:')
    verify(authored, 3)
    verify(marked, 3)
    if args.keep_generated:
        args.keep_generated.mkdir()
        check_producer(args.keep_generated)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            check_producer(Path(tmp))


if __name__ == '__main__':
    main()
