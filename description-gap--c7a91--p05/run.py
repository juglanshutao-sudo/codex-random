"""Schedule a description session and export a recording sheet and text track."""
import argparse
import csv
from dataclasses import asdict
import html
import json
from pathlib import Path
import tempfile

from formats import load_script, parse_vtt, stamp
from scheduler import free_gaps, schedule


def largest(gaps, start, end):
    """Longest intersection, retaining the earliest in case of equal duration."""
    best = None
    for a, b in gaps:
        a, b = max(a, start), min(b, end)
        if b > a and (best is None or b - a > best[1] - best[0]):
            best = a, b
    return best


def interval_record(span):
    if span is None:
        return {'start_ms': None, 'end_ms': None, 'length_ms': 0}
    return {'start_ms': span[0], 'end_ms': span[1], 'length_ms': span[1] - span[0]}


def compile_plan(duration, lines, protected, required=()):
    gaps = free_gaps(duration, [(c.start, c.end) for c in protected])
    takes, (weight, count, finish), peak = schedule(lines, gaps, required)
    by_line = {t.line: t for t in takes}
    next_index = 0
    missed, recorded = [], []
    for i, line in enumerate(lines):
        if i in by_line:
            take = by_line[i]
            next_index += 1
            recorded.append({'id': line.id, 'cue_id': f'ad-{next_index:04d}',
                             'text': line.text, 'start_ms': take.start, 'end_ms': take.end,
                             'duration_ms': line.duration, 'weight': line.weight})
            continue
        prev = takes[next_index - 1] if next_index else None
        nxt = takes[next_index] if next_index < len(takes) else None
        first = max(line.start, prev.end if prev else 0)
        last = min(line.end, nxt.start if nxt else duration)
        alone = interval_record(largest(gaps, line.start, line.end))
        locked = interval_record(largest(gaps, first, last))
        reason = ('window_too_short' if line.end-line.start < line.duration else
                  'protected_audio' if alone['length_ms'] < line.duration else 'ordered_competition')
        missed.append({'id': line.id, 'text': line.text, 'weight': line.weight,
                       'duration_ms': line.duration, 'window_ms': [line.start, line.end],
                       'reason': reason, 'longest_alone': alone, 'longest_keep_selected': locked,
                       'shorten_by_ms': max(0, line.duration - locked['length_ms']),
                       'previous_selected': lines[prev.line].id if prev else None,
                       'next_selected': lines[nxt.line].id if nxt else None,
                       'protected_sources': [{'track': c.track, 'ordinal': c.ordinal, 'id': c.id}
                                             for c in protected if c.start < line.end and c.end > line.start]})
    plan = {'schema_version': 1, 'duration_ms': duration, 'weight': weight, 'count': count,
            'finish_ms': finish, 'peak_frontier': peak, 'gaps_ms': gaps,
            'protected': [asdict(c) for c in protected], 'selected': recorded, 'omitted': missed}
    if required:
        plan['required_ids'] = sorted(set(required))
    return plan


REASONS = {'window_too_short': '原画面窗口短于整句录音',
           'protected_audio': '窗口内对白或关键声音切断了录音所需的连续时间',
           'ordered_competition': '单独可排；与已选句的次序或占时冲突'}


def export(plan, dest):
    with (dest / 'recording.tsv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(['cue_id', 'script_id', 'start', 'end', 'duration_ms', 'weight', 'text'])
        for r in plan['selected']:
            writer.writerow([r['cue_id'], r['id'], stamp(r['start_ms']), stamp(r['end_ms']),
                             r['duration_ms'], r['weight'], r['text']])
    vtt = ['WEBVTT\n']
    report = [f"片长 {stamp(plan['duration_ms'])}。排入 {plan['count']} 条，重要度合计 {plan['weight']}。",
              '', '录制顺序']
    for r in plan['selected']:
        begin, end = stamp(r['start_ms']), stamp(r['end_ms'])
        vtt.append(f"{r['cue_id']}\n{begin} --> {end}\n{html.escape(r['text'], quote=False)}\n")
        report.append(f"{begin} 至 {end}　{r['id']}　{r['text']}")
    if not plan['selected']:
        report.append('无已排入口述。')
    report.extend(['', '落选与改稿'])
    for r in plan['omitted']:
        span = r['longest_keep_selected']
        report += [f"{r['id']}　{r['text']}", REASONS[r['reason']] + '。',
                   f"录音 {r['duration_ms']} 毫秒。独自可用的最长连续空档为 {r['longest_alone']['length_ms']} 毫秒。"]
        if span['length_ms']:
            report.append(f"若保持本次其余排程，可在 {stamp(span['start_ms'])} 至 {stamp(span['end_ms'])} 间录制，最多 {span['length_ms']} 毫秒，须缩短 {r['shorten_by_ms']} 毫秒。")
        else:
            report.append('保持本次其余排程时，可用的连续时间为零。可调整画面窗口或改编脚本后重排。')
        report.append(f"前一条 {r['previous_selected'] or '片头'}，后一条 {r['next_selected'] or '片尾'}。")
        for c in r['protected_sources']:
            report.append(f"窗口内保护提示　{c['track']} 第 {c['ordinal']} 条（{c['id'] or '无标识'}）")
        report.append('')
    if not plan['omitted']:
        report.append('全部排入。')
    (dest / 'description.vtt').write_text('\n'.join(vtt) + '\n', encoding='utf-8')
    (dest / 'session.txt').write_text('\n'.join(report) + '\n', encoding='utf-8')
    (dest / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='将有定长录音的画面描述排入对白和关键音效之间。')
    parser.add_argument('script', type=Path, help='含片长、候选窗口和实测或预算录音时长的 JSON')
    parser.add_argument('--protect', action='append', type=Path, required=True, help='本地时间轴 WebVTT，可重复')
    parser.add_argument('--require', action='append', default=[], metavar='ID', help='必录脚本条目，可重复；在约束下重新优化其余录音')
    parser.add_argument('--out', type=Path, required=True, help='新建的输出目录')
    args = parser.parse_args()
    try:
        duration, lines = load_script(args.script.read_text(encoding='utf-8-sig'))
        cues = []
        for i, path in enumerate(args.protect, 1):
            cues.extend(parse_vtt(path.read_text(encoding='utf-8-sig'), f'{i}:{path.name}', duration))
        plan = compile_plan(duration, lines, cues, args.require)
        if args.out.exists() or args.out.is_symlink():
            raise ValueError('输出目录已存在，请指定新目录')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.out.parent) as work:
            staging = Path(work) / 'session'
            staging.mkdir()
            export(plan, staging)
            staging.rename(args.out)
        print(f"{plan['count']}/{len(lines)} 条已排入，重要度 {plan['weight']}；结果位于 {args.out}")
    except (ValueError, OSError) as err:
        parser.exit(2, f'输入或输出错误：{err}\n')


if __name__ == '__main__':
    main()
