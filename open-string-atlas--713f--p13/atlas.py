#!/usr/bin/env python3
"""Build a scordatura comparison folio, MusicXML parts and PCM."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from engine import arrange
from export import write_wav, write_xml

HERE=Path(__file__).resolve().parent


def build(raw, out):
    report=arrange(raw)
    out.mkdir(parents=True,exist_ok=True)
    # Prepare all outputs before publishing the first, so input/encoding
    # failures do not leave a mix of unrelated editions in the destination.
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        staged=Path(tmp)
        for i,t in enumerate(report['tunings'],1):
            if t['possible']:
                for what in ('written','sound'):
                    write_xml(report,t,what,staged/f'tuning-{i}-{what}.musicxml')
                write_wav(report,t,staged/f'tuning-{i}.wav')
        data=json.dumps(report,ensure_ascii=False,indent=2)
        (staged/'routes.json').write_text(data+'\n',encoding='utf-8')
        template=(HERE/'folio.html').read_text(encoding='utf-8')
        (staged/'index.html').write_text(template.replace('__SCORE_DATA__',data.replace('<','\\u003c')),encoding='utf-8')
        for item in sorted(staged.iterdir(),key=lambda p:p.name=='index.html'):
            item.replace(out/item.name)
    return report


def main():
    parser=argparse.ArgumentParser(description='将同一段小提琴实音乐句排成多种变格定弦的排练谱')
    parser.add_argument('score',type=Path,nargs='?',default=HERE/'examples/crosswind.json')
    parser.add_argument('--out',type=Path,default=Path('output'),help='输出目录 (默认 output)')
    args=parser.parse_args()
    try:
        report=build(json.loads(args.score.read_text(encoding='utf-8')),args.out)
    except (OSError,ValueError) as err:
        parser.exit(2,f'编谱失败：{err}\n')
    print(f"{report['title']} · {args.out/'index.html'}")
    for t in report['tunings']:
        detail=(f"代价 {t['cost']}，换把距离 {t['shift_distance']}，空弦 {t['open_count']}"
                if t['possible'] else '；'.join(f"事件 {e['event']} {e['reason']}" for e in t['errors']))
        print(f"{t['name']}  {detail}")


if __name__=='__main__':
    main()
