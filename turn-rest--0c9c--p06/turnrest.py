#!/usr/bin/env python3
"""谱隙 · Compute and export a score-specific page-turn plan."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from planner import boundaries, metrics, paginate, physical, scheduled_edges
from report import marked_xml, report
from score import ScoreError, load, num, read_score


def plan(path, capacity, seconds, layout, fallback, tempo_percent=Fraction(100)):
    root, original, prefix = load(path)
    bars, clock, warnings = read_score(root, fallback)
    if len(bars)>10000:
        raise ScoreError('请拆成不超过 10,000 小节的乐章。')
    if tempo_percent != 100:
        from score import Clock
        clock = Clock({q: bpm*tempo_percent/100 for q,bpm in zip(clock.points,clock.bpms)})
    edges = boundaries(bars, clock, seconds)
    sizes = paginate(len(bars), edges, seconds, capacity, layout)
    fixed = [capacity] * (len(bars)//capacity)
    if len(bars)%capacity:
        fixed.append(len(bars)%capacity)
    def summary(sizes):
        trouble, missing, count, unused = metrics(sizes, edges, seconds, capacity, layout)
        return dict(pages=count, sizes=sizes, turns=sum(physical(i,layout) for i in range(1,count)),
                    trouble=trouble, missing_seconds=float(missing), squared_empty_slots=unused)
    pages, cuts, at = [], [], 0
    for p, size in enumerate(sizes, 1):
        end = at + size
        action = 'end' if end == len(bars) else ('turn' if physical(p,layout) else 'spread')
        pages.append(dict(page=p,first=at+1,last=end,first_label=bars[at].label,
                          last_label=bars[end-1].label,action=action))
        if end < len(bars):
            cuts.append(end)
        at = end
    optimized, baseline = summary(sizes), summary(fixed)
    edges = scheduled_edges(sizes, edges, seconds, layout)
    for e in edges:
        e['max_tempo_percent'] = float(tempo_percent * e['seconds'] / seconds)
        for k,v in list(e.items()):
            if isinstance(v,Fraction):
                e[k] = float(v)
                if k == 'seconds':
                    e['exact_seconds'] = str(v)
    data = dict(title=root.findtext('work/work-title') or root.findtext('movement-title') or Path(path).stem,
                part=root.findtext('part-list/score-part/part-name') or '分谱',
                layout=layout, capacity=capacity, required_s=float(seconds), tempo_percent=float(tempo_percent),
                measures=len(bars), duration_s=float(clock.seconds(bars[-1].end)),
                tempo=[dict(quarter=str(q),qpm=str(b)) for q,b in zip(clock.points,clock.bpms)],
                result=optimized, fixed_fill=baseline, pages=pages, boundaries=edges, warnings=warnings)
    return data, marked_xml(original,prefix,set(cuts))


def run(argv=None):
    parser = argparse.ArgumentParser(description='Turn Rest · 分析一名演奏者分谱中的双手休止，生成排版谱与翻页单。')
    parser.add_argument('score', type=Path, help='单 part 的 .musicxml/.xml/.mxl')
    parser.add_argument('--capacity',type=int,default=5,metavar='N',help='每页最多小节数，默认 5')
    parser.add_argument('--seconds',default='1.5',metavar='S',help='翻一次所需秒数，默认 1.5')
    parser.add_argument('--tempo-percent',default='100',metavar='PCT',help='排练速度相对原谱的百分比，默认 100，仅调整计算时钟')
    parser.add_argument('--layout',choices=['single','book'],default='single',help='单面或第一页在右的双面谱')
    parser.add_argument('--fallback-qpm', default='96',metavar='BPM',help='谱首无速度时的四分音符/分，默认 96')
    parser.add_argument('--out',type=Path,required=True,help='新的输出目录；会创建上级目录')
    args = parser.parse_args(argv)
    try:
        if not 1<=args.capacity<=128:
            raise ScoreError('capacity 范围为 1–128 小节。')
        sec = num(args.seconds,'seconds',True)
        fallback = num(args.fallback_qpm,'fallback-qpm',True)
        if args.out.exists():
            raise ScoreError(f'输出目录已存在，请换一个新目录：{args.out}')
        tempo_percent = num(args.tempo_percent,'tempo-percent',True)
        if not 1 <= tempo_percent <= 500:
            raise ScoreError('tempo-percent 范围 1–500。')
        data, marked = plan(args.score, args.capacity, sec, args.layout, fallback, tempo_percent)
        args.out.parent.mkdir(parents=True,exist_ok=True)
        temp = Path(tempfile.mkdtemp(prefix='.turn-rest-',dir=args.out.parent))
        try:
            (temp/'plan.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
            (temp/'marked.musicxml').write_bytes(marked)
            (temp/'turn-sheet.html').write_text(report(data),encoding='utf8')
            temp.rename(args.out)
        finally:
            if temp.exists():
                shutil.rmtree(temp)
        s = data['result']
        print(f'{data["title"]} · {s["pages"]} 页 / {s["turns"]} 次翻页 / {s["trouble"]} 处需处理\n{args.out / "turn-sheet.html"}')
        return 0
    except (ValueError, OSError, ET.ParseError, zipfile.BadZipFile, RuntimeError, OverflowError) as e:
        print(f'Turn Rest：{e}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(run())
