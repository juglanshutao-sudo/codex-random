"""Offline checks and an optional independent SciPy check on a downloaded matrix."""
import gzip
import hashlib
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from blocks import analyze
from market import read_market, load_market


def fixture(field, symmetry, body, policy='nonzero'):
    signature = f'%%MatrixMarket matrix coordinate {field} {symmetry}\n'
    return read_market(StringIO(signature + body), policy)


def run_cli(path, *flags):
    return subprocess.run([sys.executable, '-B', 'run.py', str(path), *flags], capture_output=True)


def offline():
    model = Path('examples/assembled.mtx')
    for policy, expected_rank, expected_edges in [('nonzero',2,4),('stored',4,6)]:
        p = run_cli(model, '--json', '--incidence', policy)
        p.check_returncode()
        report = json.loads(p.stdout)
        meta = report['matrix_market']
        assert (meta['records'], meta['duplicate_records'], meta['explicit_zero_records'],
                meta['cancelled_coordinates']) == (8,2,1,1)
        assert (report['structural_rank'], meta['expanded_incidence']) == (expected_rank,expected_edges)
        print(f"assembly, {policy}: {meta['records']} records → {expected_edges} incidences, structural rank {expected_rank}")
    tests = [
        ('integer','symmetric','3 3 2\n2 1 -2\n3 3 8', {(2,1),(1,2),(3,3)}),
        ('pattern','symmetric','2 2 2\n2 1\n2 1', {(2,1),(1,2)}),
        ('complex','hermitian','2 2 2\n1 1 2 0\n2 1 0 4', {(1,1),(2,1),(1,2)}),
        ('real','skew-symmetric','3 3 1\n3 1 -3D+01', {(3,1),(1,3)}),
        ('complex','general','1 2 3\n1 1 .2 -1\n1 1 -.2 1\n1 2 0 1e-800', {(1,2)}),
        ('pattern','general','0 4 0', set()),
        ('real','general','3 0 0', set()),
        ('integer','general','1 1 2\n1 1 92233720368547758080\n1 1 -92233720368547758080',set()),
    ]
    for field, sym, body, edges in tests:
        model, meta = fixture(field,sym,body)
        assert {(int(r[1:]),int(c[1:])) for r,c in model['incidence']} == edges
        assert meta['expanded_incidence'] == len(edges)
    print(f"{len(tests)} exact-support fixtures: four fields, four symmetry modes, empty dimensions and exact cancellation")
    errors = [
        ('real','general','2 2 1'), ('real','general','2 2 0\n1 1 2'),
        ('pattern','general','1 1 1\n1 2'), ('integer','general','1 1 1\n1 1 1.2'),
        ('real','symmetric','1 2 0'), ('real','symmetric','2 2 1\n1 2 1'),
        ('complex','hermitian','2 2 1\n1 1 3 2'), ('real','skew-symmetric','1 1 1\n1 1 0'),
        ('real','general','1 1 1\n1 1 nan'), ('complex','general','2 2 1\n1 1 1'),
        ('pattern','skew-symmetric','2 2 0'), ('silly','general','1 1 0'),
        ('real','general','1 1 1\n1 1 2e-10001'),
    ]
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'invalid.mtx'
        for field, sym, body in errors:
            f.write_text(f'%%MatrixMarket matrix coordinate {field} {sym}\n'+body)
            p = run_cli(f, '--json')
            assert p.returncode == 2 and not p.stdout and b'line ' in p.stderr, p
        compressed = Path(d)/'VALID.MTX.GZ'
        compressed.write_bytes(gzip.compress(Path('examples/assembled.mtx').read_bytes()))
        p = run_cli(compressed, '--json')
        p.check_returncode()
        assert json.loads(p.stdout)['structural_rank'] == 2
        original = compressed.read_bytes()
        compressed.write_bytes(original[:10] + b'\xff' + original[11:])
        corrupt = run_cli(compressed, '--json')
        assert corrupt.returncode == 2 and not corrupt.stdout
        assert b'DEFLATE' in corrupt.stderr and b'Traceback' not in corrupt.stderr
        compressed.write_bytes(original[:-4])
        bad = run_cli(compressed, '--json')
        assert bad.returncode == 2 and not bad.stdout
    print(f"{len(errors)} invalid Matrix Market streams and truncated/corrupt gzip rejected; gzip round trip passed")


def public_benchmark(path):
    import scipy
    from scipy.io import mmread
    from scipy.sparse.csgraph import structural_rank
    digest = hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()
    assert digest == '90681443b885c9b8781354fa6bfeab8ecb8c53f0f7a4a8961cc4469eb6e2a187'
    model, meta = load_market(path, 'nonzero')
    reference = mmread(path).tocsr()
    reference.eliminate_zeros()
    positions = {(int(r)+1,int(c)+1) for r,c in zip(*reference.nonzero())}
    assert positions == {(int(r[1:]),int(c[1:])) for r,c in model['incidence']}
    p = run_cli(path, '--json')
    p.check_returncode()
    result = json.loads(p.stdout)
    assert result['structural_rank'] == int(structural_rank(reference))
    assert result['matrix_market'] == meta
    print(f"BCSSTK01; uncompressed SHA256 {digest}")
    print(f"SciPy {scipy.__version__}: all {len(positions)} expanded coordinates identical, "
          f"shape {reference.shape}, {meta['records']} records, structural rank {result['structural_rank']}")
    print("well-determined block sizes:", [len(b['equations']) for b in result['blocks'] if b['id'].startswith('B')])


if __name__ == '__main__':
    offline()
    if len(sys.argv) == 2:
        public_benchmark(Path(sys.argv[1]))
