"""Send only the current beat after reading the previous decision from stdout."""
import json
from pathlib import Path
import select
import subprocess
import sys

root = Path(sys.argv[1])
source = root / 'source'
calls = []
for name in ('post', 'wide-lead'):
    for last_go, proof in [(2, 2), (3, 2), (3, 1)]:
        args = [sys.executable, '-B', '-u', str(source / 'clock.py'), 'dispatch', str(source / 'rehearsal' / (name + '.json')),
                str(root / (name + '.graph.json')), '--observations', '/dev/stdin']
        with subprocess.Popen(args, cwd=source, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            records = []
            for tick in range(5):
                obs = [s for s, when in [('Proof', proof), ('Go', last_go)] if when == tick]
                packet = {'tick': tick, 'observe': obs}
                process.stdin.write((json.dumps(packet)+'\n').encode())
                process.stdin.flush()
                if not select.select([process.stdout], [], [], 3)[0]:
                    process.kill()
                    raise RuntimeError(f'{name} no response for tick {tick} before supplying the future beat')
                line = process.stdout.readline()
                if not line:
                    raise RuntimeError(process.stderr.read().decode())
                action = json.loads(line)
                beat = last_go + 1 if name == 'post' else 1
                expected = {s for s, when in [('Cut', last_go), ('Beat', beat)] if when == tick}
                assert action['tick'] == tick and set(action['act']) == expected, (packet, action)
                records.append({'supplied': packet, 'received_before_next_input': action})
            process.stdin.close()
            tail = json.loads(process.stdout.readline())
            assert tail == {'finished': {'Z': 0, 'Go': last_go, 'Proof': proof, 'Cut': last_go, 'Beat': beat}}, tail
            assert process.wait(timeout=3) == 0
            calls.append({'name': name, 'proof': proof, 'go': last_go, 'ticks': records, 'done': tail})
(root/'live.json').write_text(json.dumps(calls, indent=2)+'\n')
print(f'{len(calls)} live sessions, {sum(len(c["ticks"]) for c in calls)} actions read before the next input')
