"""Change only A1's arrival. Emit raw observations as CSV, with both policies replayed."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from clock import compare, load_json
from tickcheck import check


def main():
    data = load_json('examples/standard.json')
    data['requests'][1]['arrival'] = 1
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(('A1_arrival', 'policy', 'completion_order', 'hits', 'command_count', 'B0_wait', 'finish'))
    for arrival in range(10):
        data['requests'][2]['arrival'] = arrival
        result = compare(data)
        check(data, result)
        for policy, trace in result.items():
            runs = trace['services']
            b0 = next(r for r in runs if r['id'] == 'B0')
            out.writerow((arrival, policy, ' '.join(r['id'] for r in runs), sum(r['hit'] for r in runs),
                          len(trace['commands']), b0['wait'], trace['finish']))


if __name__ == '__main__':
    main()
