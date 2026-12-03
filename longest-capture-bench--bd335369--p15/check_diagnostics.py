"""Regression probes for segment location and witnesses at each prefix."""
import json
import subprocess
import sys

from draughts import adjudicate, enumerate_moves
from verify import read

CASES = (
    ('initial', (31,26,21), 'after_quiet_move', 2),
    ('initial', (32,28,23), 'after_quiet_move', 2),
    ('initial', (31,25), 'illegal_hop', 1),
    ('short', (32,23), 'must_continue', None),
    ('short', (32,21), 'short_capture', None),
    ('short', (32,23,11), 'illegal_hop', 2),
    ('short', (32,23,12,17), 'illegal_hop', 3),
    ('blocker', (28,17,39), 'illegal_hop', 2),
    ('blocker', (28,23,19), 'capture_required', 1),
    ('initial', (20,25), 'wrong_origin', None),
)


def main():
    for sample, path, reason, first_error in CASES:
        pos = read(sample)
        legal = enumerate_moves(pos).legal
        process = subprocess.run([sys.executable, '-B', 'bench.py', 'judge',
                                  f'samples/{sample}.json', *map(str,path), '--json'],
                                 capture_output=True, text=True)
        verdict = json.loads(process.stdout)
        assert process.returncode == 1
        assert (verdict['reason'], verdict.get('step')) == (reason, first_error)
        expected_witness = legal[0].data()
        for i, item in enumerate(verdict['prefixes'], 1):
            prefix = path[:i]
            matches = [m for m in legal if m.path[:i] == prefix]
            assert item['prefix'] == list(prefix)
            assert item['completions'] == len(matches)
            assert item['complete'] == any(m.path == prefix for m in matches)
            assert item['next_landings'] == sorted({m.path[i] for m in matches if len(m.path)>i})
            if matches:
                expected_witness = item['witness']
                assert expected_witness in [m.data() for m in matches]
                assert adjudicate(pos, expected_witness['path'])['status'] == 'accepted'
            else:
                assert item['witness'] is None
        assert expected_witness == verdict['witness']
        print(f"{sample} {path}: {reason}; step={first_error}; "
              f"prefix counts={[p['completions'] for p in verdict['prefixes']]}; "
              f"witness={expected_witness['path']}; exit=1")
    assert adjudicate(read('initial'), (31,26))['status'] == 'accepted'


if __name__ == '__main__':
    main()
