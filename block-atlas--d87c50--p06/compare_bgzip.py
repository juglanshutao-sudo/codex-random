"""Round-trip real indexes and range queries between Block Atlas and HTSlib."""
import gzip
import hashlib
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(*args):
    return subprocess.run(args, check=True, capture_output=True).stdout


def atlas(*args):
    return run(sys.executable, '-B', HERE/'block_atlas.py', *map(str, args))


def compare(archive, original, start, length, bgzip):
    sidecar = Path(str(archive) + '.gzi')
    atlas('index', archive)
    ours = sidecar.read_bytes()
    from_htslib = run(bgzip, '-b', str(start), '-s', str(length), archive)
    run(bgzip, '-r', archive)
    theirs = sidecar.read_bytes()
    atlas('verify', archive)
    from_atlas = atlas('slice', archive, start, length)
    expected = original[start:start+length]
    if not (expected == from_htslib == from_atlas and len(expected) == length):
        raise AssertionError('range mismatch against original')
    return {'archive': archive.name, 'compressed_bytes': archive.stat().st_size,
            'inflated_bytes': len(original), 'offset': start, 'length': length,
            'slice_sha256': hashlib.sha256(expected).hexdigest(),
            'atlas_gzi_bytes': len(ours), 'htslib_rebuilt_gzi_bytes': len(theirs),
            'identical_indexes': ours == theirs, 'both_cross_reads_match_original': True}


if __name__ == '__main__':
    bgzip = shutil.which('bgzip')
    if not bgzip:
        raise SystemExit('This optional comparison requires bgzip in PATH.')
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        small = root/'three.bgz'
        shutil.copyfile(HERE/'fixtures/three.bgz', small)
        joined = root/'joined.bgz'
        joined.write_bytes(small.read_bytes() * 2)
        binary = root/'ramp.bin'
        raw = bytes(range(256))*1100
        binary.write_bytes(raw)
        big = root/'ramp.bin.gz'
        big.write_bytes(run(bgzip, '--binary', '-c', binary))
        cases = [compare(small, gzip.decompress(small.read_bytes()), 3, 6, bgzip),
                 compare(big, raw, 65000, 140000, bgzip),
                 compare(joined, b'abcdEFGhijkl' * 2, 10, 5, bgzip)]
        print(json.dumps({'python': platform.python_version(), 'zlib': zlib.ZLIB_RUNTIME_VERSION,
                          'bgzip': run(bgzip, '--version').decode().splitlines()[0],
                          'cases': cases}, indent=2))
