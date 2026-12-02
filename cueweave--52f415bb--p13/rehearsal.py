"""Explain a saved take or compare the audio of two verified exports."""
import argparse
import csv
import json
import tempfile
from dataclasses import dataclass
from fractions import Fraction as F
from pathlib import Path

from cueweave import earliest, publish
from compare_audio import compare


@dataclass
class Take:
    path: Path
    score: dict
    trace: dict
    decisions: dict
    notes: list
    audio: dict


def load_take(path):
    """Rebuild before analysis so stale edits cannot label old recordings."""
    path = Path(path)
    def read(name):
        return json.loads((path/name).read_text(encoding='utf-8'))
    score, trace = read('score.json'), read('requests.json')
    with tempfile.TemporaryDirectory() as tmp:
        regenerated = Path(tmp)/'replay'
        publish(score,trace,regenerated)
        for name in ('decisions.json','notes.csv','audio.json','preview.wav'):
            if (regenerated/name).read_bytes() != (path/name).read_bytes():
                raise ValueError(f'{path}/{name}: saved output differs from replay; export the edited inputs to a new directory')
    with (path/'notes.csv').open(encoding='utf-8',newline='') as stream:
        notes = list(csv.DictReader(stream))
    return Take(path,score,trace,read('decisions.json'),notes,read('audio.json'))


def explain(take, rid):
    if not 1 <= rid <= len(take.trace['requests']):
        raise ValueError(f'request {rid} does not exist (total {len(take.trace["requests"])})')
    events = []
    plans = []
    origin = F(0)
    for e in take.decisions['log']:
        if e['kind']=='enter':
            origin=F(e['at'])
        if e['request']!=rid:
            continue
        events.append(e)
        if e['kind']=='plan':
            source,target=e['source'],e['target']
            t=F(e['at'])
            length=F(take.score['sections'][source]['length'])
            pickup=F(take.score['sections'][target]['pickup'])
            gates=list(map(F,take.score['routes'][source][target]))
            first=earliest(origin,length,gates,t,0)
            deadline=first-pickup
            plans.append(dict(source=source,target=target,source_enter=str(origin),evaluated=str(t),
                              pickup=str(pickup),first_gate=str(first),
                              latest_request_for_first_gate=str(deadline),
                              shortfall=str(max(F(0),t-deadline)),start=e['start'],
                              enter=e['enter'],latency=e['latency']))
    last=events[-1]['kind']
    outcome={'enter':'entered','plan':'waiting_at_end','lock':'locked_at_end',
             'deferred':'deferred_at_end'}.get(last,last)
    issued, target=take.trace['requests'][rid-1]
    return dict(request=rid,issued=str(issued),target=target,outcome=outcome,plans=plans,events=events)


def request_id(value):
    try:
        return int(value.upper().removeprefix('R'))
    except ValueError as exc:
        raise argparse.ArgumentTypeError('use a request number such as R1') from exc


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    why=sub.add_parser('explain',help='show a request, its deadline, and its eventual outcome')
    why.add_argument('take',type=Path)
    why.add_argument('request',type=request_id)
    pair=sub.add_parser('compare',help='align two saved takes by absolute sample and export a stereo audition')
    pair.add_argument('left',type=Path)
    pair.add_argument('right',type=Path)
    pair.add_argument('output',type=Path)
    args=parser.parse_args()
    try:
        if args.action=='explain':
            print(json.dumps(explain(load_take(args.take),args.request),ensure_ascii=False,indent=2))
        else:
            report=compare(load_take(args.left),load_take(args.right),args.output)
            print(f"{report['common_prefix_frames']} identical prefix frames; "
                  f"{report['shared_changed_frames']} changed samples in shared duration; {args.output}/audition.wav")
    except (ValueError,OSError) as exc:
        parser.exit(2,f'rehearsal: {exc}\n')


if __name__=='__main__':
    main()
