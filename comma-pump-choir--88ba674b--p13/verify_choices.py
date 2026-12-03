"""Reproduce the parallel-hold counterexample and measure the exported auditions from PCM."""
import csv
from fractions import Fraction as Q
from math import log2
from pathlib import Path
from tempfile import TemporaryDirectory

from verify import EX, cli
from verify_audio import decode, estimate


def run():
    reference = EX/'choices'
    parallel = EX/'parallel-hold.choir'
    original = parallel.read_text()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        broken = folder/'still-broken.choir'
        result = cli('release', parallel, 6, '-o', broken)
        assert result.returncode == 2 and not broken.exists()
        assert 'L6' in result.stderr and 'line 14' in result.stderr
        messages = cli('check', parallel)
        assert messages.returncode == 2
        assert 'L6 hold I.S -> vi.S: rejected; line 14' in messages.stderr
        for line in [8,10,12]:
            assert f'L{line} hold' in messages.stderr
        # Removing any one explicit hold manually, independent of candidate extraction,
        # lets us compare the set the CLI recommends to the actual compilable scores.
        actual = []
        for i, line in enumerate(original.splitlines(), 1):
            if line.startswith('hold '):
                edited = original.splitlines()
                edited[i-1] = '# test edit'
                file = folder/f'test-{i}.choir'
                file.write_text('\n'.join(edited))
                if cli('check', file).returncode == 0:
                    actual.append(i)
        assert actual == [8,10,12]
        print(f'parallel holds: checked every hold, including L13; successful single deletions = {actual}')
        none = cli('compare', EX/'no-single-release.choir', '-o', folder/'none')
        assert none.returncode == 2 and 'No single hold' in none.stderr and not (folder/'none').exists()
        empty = cli('check', EX/'double-edge.choir')
        assert 'No single hold' in empty.stderr
        print('second, later conflict at L15 excludes all three early repairs; no-hold conflict also yields no single release')
        dest = folder/'choices'
        assert cli('compare', parallel,'-o',dest).returncode == 0
        assert cli('compare', parallel,'-o',dest).returncode == 1
        assert cli('compare', EX/'drift.choir','-o',folder/'unneeded').returncode == 1
        assert {p.name for p in dest.iterdir()} == {p.name for p in reference.iterdir()}
        assert all(p.read_bytes() == (reference/p.name).read_bytes() for p in dest.iterdir())
        assert (dest/'source.choir').read_bytes() == parallel.read_bytes()
        with (dest/'choices.tsv').open() as table:
            rows = list(csv.DictReader(table, delimiter='\t'))
        assert [int(r['hold_line']) for r in rows] == actual
        for row, expected in zip(rows, [('T','5',220,Q(891,4)),('A','7',Q(880,3),297),('S','9',Q(3520,9),396)]):
            voice, beat, f1, f2 = expected
            assert row['voice'] == voice and row['onset_beat'] == beat
            assert Q(row['from_hz']) == f1 and Q(row['to_hz']) == f2 and Q(row['to_over_from']) == Q(81,80)
            assert 'Last/first = 1.' in cli('check', dest/row['full_score']).stdout
            rate, pcm = decode(dest/row['audition'])
            assert pcm.shape == (round(2.5*rate),1)
            pitches = []
            for a,b in [(0.28,.98),(1.51,2.21)]:
                pitches.append(estimate(pcm[round(a*rate):round(b*rate),0],rate))
            for measured,target in zip(pitches,[f1,f2]):
                assert abs(1200*log2(measured/float(target))) < .1
            jump = 1200*log2(pitches[1]/pitches[0])
            print(f"L{row['hold_line']}, {voice}, beat {beat}: measured {pitches[0]:.5f} → {pitches[1]:.5f} Hz, {jump:+.5f} cents")
        print('complete comparison packet reproduced byte-for-byte; all three edited full scores reopen and close at 1/1')


if __name__ == '__main__':
    run()
