"""Render, inspect, and replay the sandpile chamber piece."""
import argparse
import json
from pathlib import Path

from atlas import plate
from music import compile_score, write_wav


def read(path):
    return json.loads(Path(path).read_text(encoding='utf8'))


def cue(ledger, filename):
    lines = ['PERFORMER "Avalanche Score"', 'TITLE "沙落成章"', f'FILE "{filename}" WAVE']
    for i, a in enumerate(ledger['acts'], 1):
        frames = round(a['start'] / ledger['rate'] * 75)
        minutes, rest = divmod(frames, 4500)
        seconds, sub = divmod(rest, 75)
        lines += [f'  TRACK {i:02d} AUDIO', f'    TITLE "{a["title"]}"',
                  f'    INDEX 01 {minutes:02d}:{seconds:02d}:{sub:02d}']
    return '\n'.join(lines)+'\n'


def render(args):
    score = read(args.score)
    if args.seed is not None:
        score['seed'] = args.seed
    if args.mirror:
        score['orientation'] = 'mirror'
    ledger = compile_score(score)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out/'ledger.json').write_text(json.dumps(ledger,ensure_ascii=False,separators=(',',':'))+'\n', encoding='utf8')
    (out/'atlas.svg').write_text(plate(ledger), encoding='utf8')
    (out/'album.cue').write_text(cue(ledger, 'album.wav'), encoding='utf8')
    write_wav(out/'album.wav', ledger)
    print(f'{len(ledger["drops"])} drops / {ledger["frames"]} stereo frames -> {out}')


def trace(ledger, event_id):
    d_id = event_id.rpartition('.')[0]
    for d in ledger['drops']:
        if d['id'] == d_id:
            for w in d['waves']:
                if w['id'] == event_id:
                    n = ledger['size']
                    return dict(injection={k:v for k,v in d.items() if k!='waves'},
                                wave=w, seconds=round(w['at']/ledger['rate'],6),
                                cells_xy=[[s%n,s//n] for s in w['sites']])
    raise ValueError(f'unknown wave ID: {event_id}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='cmd', required=True)
    build = subs.add_parser('render', help='perform score into a WAV, plate, CUE and wave ledger')
    build.add_argument('--score', default='score.json')
    build.add_argument('--seed', type=int)
    build.add_argument('--mirror', action='store_true', help='reflect the initial bed and every injection horizontally')
    build.add_argument('--out', default='build')
    rep = subs.add_parser('replay', help='re-synthesize WAV solely from an edition ledger')
    rep.add_argument('ledger')
    rep.add_argument('wav')
    loc = subs.add_parser('trace', help='print injection, firing cells and voices at one wave')
    loc.add_argument('id')
    loc.add_argument('--ledger', default='edition/ledger.json')
    loc.add_argument('--solo', metavar='WAV', help='audition this wave alone, independently peak-normalized')
    args = parser.parse_args()
    try:
        if args.cmd == 'render':
            render(args)
        elif args.cmd == 'replay':
            write_wav(args.wav, read(args.ledger))
        else:
            ledger = read(args.ledger)
            result = trace(ledger, args.id)
            if args.solo:
                excerpt = dict(rate=ledger['rate'], frames=2*ledger['rate'],
                               drops=[dict(waves=[dict(result['wave'], at=0)])])
                write_wav(args.solo, excerpt)
            print(json.dumps(result, indent=2, ensure_ascii=False))
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(2, f'{parser.prog}: {error}\n')


if __name__ == '__main__':
    main()
