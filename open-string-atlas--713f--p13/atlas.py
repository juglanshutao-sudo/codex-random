#!/usr/bin/env python3
"""Build a scordatura comparison folio, MusicXML parts and PCM."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from engine import arrange
from export import write_wav, write_xml
from publish import OUTPUT, digest, publish

HERE=Path(__file__).resolve().parent


def media(report, folder):
    for i,t in enumerate(report['tunings'],1):
        if t['possible']:
            for what in ('written','sound'):
                write_xml(report,t,what,folder/f'tuning-{i}-{what}.musicxml')
            write_wav(report,t,folder/f'tuning-{i}.wav')


def legacy(out, staged):
    # V1 predated ownership manifests. Recognize the embedded report and
    # reproduce its media byte-for-byte before claiming existing files.
    page, routes=out/'index.html', out/'routes.json'
    if not page.is_file() or not routes.is_file() or page.is_symlink() or routes.is_symlink():
        return {}
    previous=page.read_text(encoding='utf-8')
    match=re.search(r'<script type="application/json" id="data">(.*?)</script>',previous,re.S)
    if not match or 'OPEN STRING ATLAS' not in previous:
        return {}
    skeleton=previous[:match.start(1)]+'__SCORE_DATA__'+previous[match.end(1):]
    known={'a13c60ecc616777d25fef72abfe35b847e7665b7f99c793b86cb26a28ac182ac',digest(HERE/'folio.html')}
    if hashlib.sha256(skeleton.encode()).hexdigest() not in known:
        return {}
    report=json.loads(routes.read_text(encoding='utf-8'))
    if json.loads(match.group(1))!=report:
        return {}
    with tempfile.TemporaryDirectory(dir=staged) as tmp:
        folder=Path(tmp)
        try:
            media(report,folder)
        except (KeyError,TypeError,IndexError,OverflowError):
            raise ValueError('已有的无清单谱台内容无法验证，请使用新目录') from None
        files={p.name:digest(p) for p in folder.iterdir() if OUTPUT.fullmatch(p.name)}
    files.update({'index.html':digest(page),'routes.json':digest(routes)})
    return files


def build(raw, out):
    report=arrange(raw)
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        staged=Path(tmp)
        media(report,staged)
        data=json.dumps(report,ensure_ascii=False,indent=2)
        (staged/'routes.json').write_text(data+'\n',encoding='utf-8')
        template=(HERE/'folio.html').read_text(encoding='utf-8')
        (staged/'index.html').write_text(template.replace('__SCORE_DATA__',data.replace('<','\\u003c')),encoding='utf-8')
        publish(out,staged,legacy)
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
