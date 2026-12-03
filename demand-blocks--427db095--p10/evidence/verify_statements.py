"""Cross-check saved monthly findings against the independently verified whole-year ranking."""
import json
import sys
from pathlib import Path

annual = json.loads(Path(sys.argv[1]).read_text())
for name in ['v3-june.json', 'v3-january.json']:
    report = json.loads(Path(__file__).with_name(name).read_text())
    start, end = report['period_start'], report['period_end']
    good = [r for r in annual['ranking'] if start <= r['start'] < end]
    gaps = [r for r in annual['excluded'] if start <= r['start'] < end]
    assert len(good) + len(gaps) == report['expected_blocks']
    assert len(good) == report['complete_blocks'] and gaps == report['excluded']
    assert good[0]['kw'] == report['observed_max_kw']
    assert [r['start'] for r in good if r['kw'] == good[0]['kw']] == [r['start'] for r in report['peaks']]
    print(name, len(good), len(gaps), good[0]['kw'], report['verdict'])
