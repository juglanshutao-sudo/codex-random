"""Exercise the published reader path and compare fresh vs shipped exports."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from truth import BEAT_WINDOWS, results

base = Path(sys.argv[1]).resolve()
source = base / 'source'
directory = base / 'reader-output'
directory.mkdir(exist_ok=True)
env = dict(os.environ, TMPDIR=str(directory))
records = []


def check(args, *, stdin=None, expected_status=None, stdout_file=None):
    proc = subprocess.run([sys.executable, '-B', *map(str, args)], input=stdin, text=True, capture_output=True,
                          cwd=source, env=env, timeout=45)
    record = {'argv': list(map(str, args)), 'code': proc.returncode, 'stderr': proc.stderr}
    if stdin is not None:
        record['input'] = stdin
    assert proc.returncode == 0, (args, proc.stdout, proc.stderr)
    if stdout_file:
        expected = (source / stdout_file).read_bytes()
        assert expected == proc.stdout.encode(), stdout_file
        record['byte_equal_to'] = stdout_file
        record['stdout_sha256'] = hashlib.sha256(expected).hexdigest()
    else:
        record['stdout'] = proc.stdout
    if expected_status:
        assert json.loads(proc.stdout)['status'] == expected_status, (expected_status, proc.stdout)
    records.append(record)
    return proc.stdout


tree = directory / 'card.policy.json'
graph = directory / 'card.graph.json'
post, wide = 'rehearsal/post.json', 'rehearsal/wide-lead.json'
pack = 'rehearsal/evidence/'
check(['clock.py', 'dispatch', post, pack+'post.graph.json', '--observations', 'rehearsal/quiet.jsonl'], stdout_file=pack+'post-quiet.jsonl')
transcript = check(['clock.py','dispatch', wide, pack+'wide-lead.graph.json', '--interactive'], stdin='\n\nProof,Go\n\n\n')
expected_lines = [json.loads(line) for line in (source / (pack+'wide-joint.jsonl')).read_text().splitlines()]
assert all(json.loads(line[line.index('{'):]) == expected for line, expected in zip(transcript.splitlines(), expected_lines, strict=True))
check(['clock.py','check',post,'--out',tree])
check(['clock.py','compact',post,tree,'--out',graph])
check(['clock.py','replay',post,graph,'--all','--replay-budget','20'], expected_status='VERIFIED')
for tag in ('exact-lead', 'late-proof'):
    net = 'rehearsal/'+tag+'.json'
    artifact = pack + tag + '.counter.json'
    opts = ['--verify-budget', '138'] if tag == 'exact-lead' else []
    check(['clock.py','verify-counter',net,artifact,*opts],expected_status='VERIFIED')
check(['clock.py','verify-counter','rehearsal/exact-lead.json',pack+'exact-lead.counter.json','--verify-budget','137'],expected_status='UNKNOWN')
for name in BEAT_WINDOWS:
    kind = '.graph.json' if name in ('post','wide-lead') else '.result.json'
    shipped = '.graph.json' if name in ('post','wide-lead') else '.counter.json'
    f1 = source / (pack + name + shipped)
    f2 = base / (name + kind)
    assert f1.read_bytes() == f2.read_bytes()
    records.append({'identical_export': name + shipped, 'sha256': hashlib.sha256(f1.read_bytes()).hexdigest()})
oracle = json.loads(check(['rehearsal/oracle.py'], stdout_file=pack+'oracle.json'))
for name in BEAT_WINDOWS:
    truth = results(name)
    assert oracle[name]['clairvoyant_assignments'] == truth['offline_combinations']
    for key, stats in oracle[name]['models'].items():
        expected = truth['now_strategies_on_reachable_histories' if key == 'observe_then_act' else 'prior_strategies_on_reachable_histories']
        assert stats['compatible_assignments'] == expected
check(['rehearsal/check_delivery.py'], stdout_file=pack+'delivery.json')
(base/'reader.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n')
print(f'{len(records)} reader checks, saved transcript and evidence hashes')
