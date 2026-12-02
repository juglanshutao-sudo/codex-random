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
    parser.add_argument('--output', type=Path, default=ROOT/'.runs/v3/verification')
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    summary = {}
    cases = [('tutorial','won'),('capture','captured'),('retreat','retreated'),('campaign','campaign'),
             ('cooperation-capture','captured'),('cooperation-escape','retreated'),('deadline','failed')]
    for name, expected in cases:
        path = out/f'{name}-replay.json'
        practice = ['--practice',4] if name.startswith('cooperation-') else ['--practice',5] if name=='deadline' else []
        run(practice+['--new','--hub','--no-save','--plain','--quiet','--script',ROOT/f'examples/{name}.commands',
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
    cooperative = payload(out/'cooperation-escape-replay.json')
    commands = [e['command'] for e in cooperative['actions']]
    summary['cooperation_resume'] = []
    for split_tick in (157,159):
        split = next(i+1 for i,e in enumerate(cooperative['actions']) if e['public']['tick']==split_tick)
        prefix, suffix = out/f'case-{split_tick}-before.commands', out/f'case-{split_tick}-after.commands'
        prefix.write_text('\n'.join(commands[:split])+'\n')
        suffix.write_text('\n'.join(commands[split:])+'\n')
        mid, replay = out/f'case-{split_tick}-save.json', out/f'case-{split_tick}-resumed.json'
        run(['--practice',4,'--new','--hub','--save',mid,'--plain','--quiet','--script',prefix],out/f'case-{split_tick}-save-terminal.txt')
        run(['--save',mid,'--plain','--quiet','--script',suffix,'--expect','retreated','--export',replay],out/f'case-{split_tick}-resume-terminal.txt')
        resumed_case = payload(replay)
        assert resumed_case['actions']==cooperative['actions']
        assert resumed_case['final_digest']==cooperative['final_digest']
        summary['cooperation_resume'].append(dict(tick=split_tick, split_after_actions=split,
            queued_report=split_tick==157, active_perimeter=split_tick==159,
            identical_actions=True, identical_final_digest=True, separate_processes=True))
    (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print('ALL PLAYTHROUGHS AND PROCESS-BOUNDARY RESUME VERIFIED',flush=True)

if __name__=='__main__':
    main()
