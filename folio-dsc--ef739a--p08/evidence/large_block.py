"""Measure Python peak allocation on a real temporary 16 MiB byte-counted DSC page."""
from pathlib import Path
import hashlib
import sys
import tempfile
import tracemalloc

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import folio_dsc

with tempfile.TemporaryDirectory() as directory:
    ps = Path(directory) / 'large.ps'
    payload_size = 16 * 1024 * 1024
    head = b'%!PS-Adobe-3.0\n%%Pages: 1\n'
    page_header = b'%%Page: large 1\n%%BeginBinary: ' + str(payload_size).encode() + b'\n'
    page_end = b'\n%%EndBinary\nshowpage\n'
    expected = hashlib.sha256(page_header)
    with ps.open('wb') as out:
        out.write(head + page_header)
        block = bytes(65536)
        for _ in range(payload_size // len(block)):
            out.write(block)
            expected.update(block)
        out.write(page_end + b'%%EOF\n')
    expected.update(page_end)
    for mode in ('read-bytes', 'mapped'):
        tracemalloc.start()
        result = (folio_dsc.inspect(ps.read_bytes(), True) if mode == 'read-bytes'
                  else folio_dsc.inspect_file(ps, True))
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        assert not result['diagnostics'] and result['pages'][0]['sha256'] == expected.hexdigest()
        print(mode, ps.stat().st_size, 'input bytes,', peak, 'Python peak bytes,', expected.hexdigest())
