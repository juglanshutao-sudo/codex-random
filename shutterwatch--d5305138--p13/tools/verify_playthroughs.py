"""Real CLI playthroughs, standalone replay, and process-boundary save/resume."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def run(args, output):
    command = [sys.executable, '-m', 'shutterwatch']+list(map(str,args))
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    output.write_text('$ '+' '.join(command)+'\n'+result.stdout+result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(f'command exited {result.returncode}: {output}\n{result.stderr}')
    return result

def payload(path):
    return json.loads(path.read_text(encoding='utf-8'))['payload']

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT/'.runs/verification')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    for name, expected in [('tutorial','won'),('capture','captured'),('retreat','retreated'),('campaign','campaign')]:
        path = out/f'{name}-replay.json'
        run(['--new','--hub','--no-save','--plain','--quiet','--script',ROOT/f'examples/{name}.commands',
             '--expect',expected,'--export',path],out/f'{name}-terminal.txt')
        run(['replay',path],out/f'{name}-verification.txt')
        data = payload(path)
        final = data['actions'][-1]['public']
        summary[name] = dict(actions=len(data['actions']),status=final['status'],mission=final['mission'],
                             tick=final['tick'],digest=data['final_digest'],inventory=final['inventory'],
                             completed=final['completed'],support=final['support'])
        print(name,summary[name],flush=True)
    full = payload(out/'campaign-replay.json')
    wins = [e['public'] for e in full['actions'] if e['command']=='extract' and e['public']['status']=='won']
    assert len(wins)==8 and wins[-1]['completed']==list(range(8))
    assert wins[-1]['inventory']==dict(coin=6,cloth=3,smoke=2,wedge=2)
    summary['chapters'] = [dict(mission=f['mission'],ticks=f['tick'],carried=f['carried'],support=f['support']) for f in wins]
    commands = [e['command'] for e in full['actions']]
    split = len(commands)//2
    (out/'before.commands').write_text('\n'.join(commands[:split])+'\n')
    (out/'after.commands').write_text('\n'.join(commands[split:])+'\n')
    mid = out/'midpoint-save.json'
    resumed = out/'resumed-replay.json'
    run(['--new','--hub','--save',mid,'--plain','--quiet','--script',out/'before.commands'],out/'midpoint-terminal.txt')
    run(['--save',mid,'--plain','--quiet','--script',out/'after.commands','--expect','campaign','--export',resumed],out/'resume-terminal.txt')
    restored = payload(resumed)
    assert restored['final_digest']==full['final_digest']
    assert restored['actions']==full['actions']
    summary['resume'] = dict(split_after_actions=split, identical_actions=True, identical_final_digest=True,
                             final_digest=restored['final_digest'], separate_processes=True)
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print('ALL PLAYTHROUGHS AND PROCESS-BOUNDARY RESUME VERIFIED',flush=True)

if __name__=='__main__':
    main()
