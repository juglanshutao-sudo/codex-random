"""Run documented CLI flows, reopen the checked-in exports and compare upstream oracles."""
from pathlib import Path
import csv
import io
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core import replay
from tempfile import TemporaryDirectory

demo = sorted(str(p.relative_to(ROOT)) for p in (ROOT / 'examples/releases').glob('*.json'))
fixtures = ROOT / 'tests/fixtures'


def run(command, *args):
    cmd = [sys.executable, 'rewind.py', command, *demo, '--ocid', 'ocds-213czf-000-00002', *args]
    return subprocess.run(cmd, cwd=ROOT, check=True, capture_output=True, text=True).stdout


def check(condition, message):
    if not condition:
        raise SystemExit('FAIL ' + message)
    print('PASS ' + message)


with TemporaryDirectory() as tmp:
    for expected in sorted(fixtures.glob('*-compiled.json')):
        name = expected.name.removesuffix('-compiled.json')
        data = json.loads((fixtures / (name+'.json')).read_text())
        source = Path(tmp) / 'package.json'
        source.write_text(json.dumps(dict(version='1.1', releases=data)))
        check(replay([source],data[0]['ocid'])[0] == json.loads(expected.read_text()), 'upstream 1.1 · ' + name)

outputs = ROOT / 'examples/output'
for filename, args in [('compiled.json', ('snapshot',)), ('january.json', ('snapshot','--as-of','2016-01-31')),
                       ('estimate-history.csv', ('history','--path','/tender/value/amount')),
                       ('award-history.jsonl', ('history','--path','/awards','--format','jsonl'))]:
    check((outputs / filename).read_text() == run(*args), 'CLI byte reproduction · ' + filename)

final = json.loads((outputs/'compiled.json').read_text())
check(final == json.loads((fixtures/'guidance.expected').read_text()), 'all compiled fields equal official guidance record')
table = list(csv.DictReader(io.StringIO((outputs/'estimate-history.csv').read_text())))
check([(row['before'],row['after']) for row in table] == [('null','1000'),('1000','2000')], 'CSV reopen · estimate before/after')
for row in table:
    source, index = row['source'].split('#/releases/')
    release = json.loads((ROOT/source).read_text())['releases'][int(index)]
    check(release['id']==row['release_id'] and release['date']==row['date'], 'CSV source pointer · '+release['id'])
award_rows = [json.loads(line) for line in (outputs/'award-history.jsonl').read_text().splitlines()]
check({r['release_id'] for r in award_rows if r['path'].endswith('/value/amount')} ==
      {'ocds-213czf-000-00002-01-award1','ocds-213czf-000-00002-01-award2'}, 'JSONL reopen · distinct source award notices')
