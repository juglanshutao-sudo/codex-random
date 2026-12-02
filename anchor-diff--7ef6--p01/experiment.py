"""Print deterministic per-case results as CSV; all texts are locally generated."""
import csv
import random
import sys

from anchor_diff import compare


def cases():
    for family in ('local', 'repeat', 'blank', 'move'):
        for n in (64, 240):
            for seed in range(12):
                rng = random.Random(seed)
                a = [f'Speaker {i}: cue {i}\n' for i in range(n)]
                if family == 'repeat':
                    a = [f'Speaker {rng.randrange(4)}\n' for _ in a]
                elif family == 'blank':
                    a = [line if rng.random() < .25 else '\n' for line in a]
                else:
                    a[::5] = ['[pause]\n'] * len(a[::5])
                b = a[:]
                if family == 'move':
                    start = rng.randrange(n//4)
                    width = n//3
                    block = b[start:start+width]
                    del b[start:start+width]
                    end = rng.randrange(len(b)//2,len(b)+1)
                    b[end:end] = block
                else:
                    pos = rng.randrange(len(b)-4)
                    del b[pos:pos+3]
                    pos = rng.randrange(len(b)+1)
                    b[pos:pos] = ['New cue A\n','New cue B\n']
                    pos = rng.randrange(len(b)-3)
                    b[pos:pos+3] = ['Correction one\n','Correction two\n']
                yield family,n,seed,a,b
    yield 'crossing',4,0,list('xaaa'),list('aaax')


def rows():
    for family,n,seed,a,b in cases():
        methods = compare(a,b)['methods']
        anchor,full,sequence = (methods[m] for m in ('anchor','full','sequence'))
        yield dict(family=family,size=n,seed=seed,source=len(a),target=len(b),
                   unique_anchors=anchor['work']['anchors'], anchor_edits=anchor['edits'],
                   full_edits=full['edits'],sequence_edits=sequence['edits'],
                   anchor_cells=anchor['work']['dp_cells'],full_cells=full['work']['dp_cells'],
                   anchor_peak_row=anchor['work']['peak_row_width'],full_peak_row=full['work']['peak_row_width'],
                   replayed=3)


def run(stream):
    writer = None
    for row in rows():
        if writer is None:
            writer = csv.DictWriter(stream,fieldnames=list(row),lineterminator='\n')
            writer.writeheader()
        writer.writerow(row)


if __name__ == '__main__':
    run(sys.stdout)
