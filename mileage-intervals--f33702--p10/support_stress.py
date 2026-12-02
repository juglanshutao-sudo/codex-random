"""Replay the audit on deliberately unsupported held-out weights with fixed training data."""
from pathlib import Path
from tempfile import TemporaryDirectory

from mileage import SOURCE, report, train


def rewrite_weights(source, destination, ids, weight):
    lines = source.read_text().splitlines()
    for row_id in ids:
        numbers, name = lines[row_id-1].split('"', 1)
        fields = numbers.split()
        fields[4] = str(weight)
        lines[row_id-1] = ' '.join(fields) + ' "' + name
    destination.write_text('\n'.join(lines) + '\n')


def main():
    baseline = train(SOURCE, 554, .9)
    with TemporaryDirectory() as directory:
        custom = Path(directory) / 'counterfactual.data'
        for label, ids in (
            ('One historical car and every future car', {baseline['held_out'][0]['id']} |
             {r['id'] for r in baseline['held_out'] if r['partition'] == 'future'}),
            ('Every held-out car', {r['id'] for r in baseline['held_out']}),
        ):
            rewrite_weights(SOURCE, custom, ids, 40000)
            stress = train(custom, 554, .9)
            assert stress['model'] == baseline['model']
            assert stress['calibration'] == baseline['calibration']
            print(f'{label}: {len(ids)} synthetic 40000 lb weights')
            report(stress)
            print()


if __name__ == '__main__':
    main()
