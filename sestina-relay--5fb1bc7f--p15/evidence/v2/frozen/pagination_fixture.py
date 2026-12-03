"""Create the independent reviewer's long-line case using the public handoff commands."""
import json
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)

def cli(*args):
    proc = subprocess.run([sys.executable, str(root/'relay.py'), *map(str,args)],
                          capture_output=True, text=True, check=True)
    print(proc.stdout.strip())

seed = root/'examples/edition/baseline.json'
packet = out/'long-packet.json'
cli('deal', seed, packet, '--author','River', '--parts','I','II','III')
p = json.loads(packet.read_text(encoding='utf-8'))
for n,(k,line) in enumerate(p['entries'].items(),1):
    p['entries'][k] = (f'Proofmark{n:02} by the ferry, under the window where we used '
                       f'to wave before the first boat departed. {line}')
packet.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
cli('merge', seed, out/'long-session.json', packet)
for label, session in [('short', root/'examples/edition/session.json'), ('long', out/'long-session.json')]:
    cli('publish',session,out/label)
    cli('publish',out/label/'session.json',out/(label+'-reopened'))
    for f in (out/label).iterdir():
        assert f.read_bytes() == (out/(label+'-reopened')/f.name).read_bytes(),f.name
    print(f'{label}: five edition files byte-identical after reopening')
