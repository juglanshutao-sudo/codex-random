"""Author diagnostic trace from a verified real CLI replay; not a blind-play oracle."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from shutterwatch.storage import verify


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, default=ROOT/'evidence/v3')
    args = parser.parse_args()
    directory = args.directory.resolve()
    result = {'scope':'author diagnostic: hidden guard state from verified ordinary-command CLI replays', 'branches':{}}
    for name in ('cooperation-capture','cooperation-escape'):
        session, frames = verify(directory/f'{name}-replay.json', collect_frames=True)
        timeline = []
        for action, state in enumerate(frames):
            w = state['world']
            if w is None or w['tick'] < 156:
                continue
            timeline.append(dict(action=action,tick=w['tick'],player=w['player'],status=w['status'],
                guards=[{field:g[field] for field in ('id','pos','facing','mode','role','target','post','phase','case')}
                        for g in w['guards']],queued_reports=w['reports'],heard_reports=w['heard_reports']))
        result['branches'][name] = dict(replay=f'{name}-replay.json',actions=len(session.history),
            final_digest=session.digest(),final_status=session.world['status'],timeline=timeline)
    path = directory/'cooperation-timeline.json'
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(f'{path}: verified both real CLI replays before extracting author diagnostic states')


if __name__=='__main__':
    main()
