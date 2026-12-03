"""Check the public CLI against known text created before transport encoding."""
import base64
import json
import subprocess
import sys
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

CLI = Path(__file__).resolve().parents[1] / 'rehearse.py'


def wire(text, charset, kind):
    data = text.encode(charset)
    if kind == 'B':
        payload = base64.b64encode(data)
    else:
        payload = ''.join(f'={byte:02X}' for byte in data).encode('ascii')
    return b'=?' + charset.encode('ascii') + b'?' + kind.encode('ascii') + b'?' + payload + b'?='


def main():
    with TemporaryDirectory(prefix='p08-transport-') as tmp:
        root = Path(tmp)
        mail = root / 'mail'
        mail.mkdir()
        before, after = root / 'before.sieve', root / 'after.sieve'
        before.write_text('keep;', encoding='utf-8')
        after.write_text('require "fileinto";\n'
                         'if header :comparator "i;octet" "Subject" "ÄPrint" {fileinto "Exact";}\n'
                         'elsif header :is "Subject" "ÄPrint" {fileinto "ASCII";}\n'
                         'else {keep;}\n', encoding='utf-8')
        # Folder labels are specified before generating MIME transport bytes.
        labeled = [('ÄPrint', 'Exact'), ('ÄpRINT', 'ASCII'), ('äPrint', 'INBOX'),
                   ('ÄPr\tint', 'INBOX'), ('Ä Print', 'INBOX')]
        edges = [('', ''), (' ', ' '), ('\t ', ' \t')]
        expected = {}
        for n, (charset, kind, (left, right), (value, folder)) in enumerate(
                product(('utf-8', 'iso-8859-1'), ('Q', 'B'), edges, labeled)):
            filename = f'{n:03d}.eml'
            raw = b'Subject: ' + wire(left + value + right, charset, kind) + b'\r\n\r\n'
            (mail / filename).write_bytes(raw)
            expected[filename] = folder
        args = [sys.executable, '-B', str(CLI), str(before), str(after), str(mail), '--json']
        result = json.loads(subprocess.run(args, check=True, capture_output=True).stdout)
        observed = {row['file']: row['new']['folders'] for row in result['messages']}
        failures = {name: [folder, observed.get(name)] for name, folder in expected.items()
                    if observed.get(name) != [folder]}
        assert not failures, failures
        assert len(observed) == len(expected)
        for folder in ('Exact', 'ASCII', 'INBOX'):
            print(f'{folder}: {sum(v == [folder] for v in observed.values())}')
        print(f'{len(expected)} labeled messages, {len(failures)} routing differences')
        assert len(result['changed']) == 24
        print(f"{len(result['changed'])} changed against an explicit keep")


if __name__ == '__main__':
    main()
