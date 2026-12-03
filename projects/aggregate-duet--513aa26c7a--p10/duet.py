"""Command-line studio for an editable serial duet."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from score import compile_score, demand, header, pairs, ScoreError
from sound import midi, waveform

def load(path):
    return json.loads(path.read_text(encoding='utf-8'))

def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def parser():
    main = argparse.ArgumentParser(description='十二音双签 · 枚举、锁定与导出')
    sub = main.add_subparsers(dest='command', required=True)
    for verb, desc in [('pairs', '列出指定乐段的互补下声部'), ('lock', '另存一个锁定配法的乐稿'),
                       ('render', '导出可回读乐稿、证书、MIDI 和试听 WAV')]:
        op = sub.add_parser(verb, help=desc)
        op.add_argument('score', type=Path)
        if verb in ('pairs', 'lock'):
            op.add_argument('section', type=int, help='乐段序号，从 1 开始')
        if verb == 'lock':
            op.add_argument('lower', help='选择的下声部形态，例如 P8')
        if verb in ('lock', 'render'):
            op.add_argument('output', type=Path, help='新的文件或目录')
    return main

def run(args):
    score = load(args.score)
    forms = header(score)
    if args.command in ('pairs', 'lock'):
        demand(1 <= args.section <= len(score['sections']), "乐段序号越界")
        section = score['sections'][args.section-1]
        upper = section.get('upper')
        options = pairs(forms, upper)
        if args.command == 'pairs':
            for option in options:
                kind = '直接逆行' if option['trivial'] else '非平凡'
                print(f"{'/'.join(option['labels']):12} {kind:4}  " +
                      ' '.join(str(x) for x in option['pcs']))
            return
        demand(any(args.lower in o['labels'] for o in options), f"{args.lower} 与 {upper} 不互补")
        section['lower'] = args.lower
        # 'x' prevents losing a composer's current version.
        with args.output.open('x', encoding='utf-8') as f:
            json.dump(score, f, ensure_ascii=False, indent=2)
            f.write('\n')
        print(f'{args.output} · 第 {args.section} 段 {upper} × {args.lower}')
        return
    events, certificate = compile_score(score)
    demand(not args.output.exists(), f"输出目录已存在，请另取版本名 {args.output}")
    with tempfile.TemporaryDirectory(dir=args.output.parent) as staging:
        folder = Path(staging) / 'duet'
        folder.mkdir()
        save(folder/'score.json', score)
        save(folder/'certificate.json', certificate)
        midi(folder/'duet.mid', events, score['bpm'])
        limits = waveform(folder/'duet.wav', events, score['bpm'])
        if limits:
            save(folder/'preview-limits.json', limits)
        folder.rename(args.output)
    if limits:
        print(f"试听提示 · {len(limits)} 个音短于一个基频周期，可听起音，音高难辨。"
              f"详见 {args.output/'preview-limits.json'}")
    print(f"{score['title']} · {len(score['sections'])} 乐段 · {len(events)} 音 · {args.output}")

if __name__ == '__main__':
    try:
        run(parser().parse_args())
    except (ScoreError, OSError, UnicodeError, json.JSONDecodeError) as error:
        print(f"乐稿错误 · {error}", file=sys.stderr)
        sys.exit(2)
