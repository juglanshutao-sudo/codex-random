"""Exact event compiler for Meeting Beat. Run python canon.py --help."""
import argparse
import csv
import json
import re
import sys
import tempfile
from collections import deque
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def rational(value):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError('时间请使用整数或有理数字符串，例如 "3/4"')
    return F(value)


def read_score(path):
    scenario = json.loads(path.read_text(encoding='utf-8'))
    score = json.loads((path.parent / scenario['score']).read_text(encoding='utf-8'))
    notes = score['theme']
    voices = score['voices']
    ids = [v['id'] for v in voices]
    note_ids = [n['id'] for n in notes]
    if (not ids or any(not isinstance(i,str) or not re.fullmatch(r'[A-Za-z0-9_-]+', i) for i in ids)
            or len({i.casefold() for i in ids})!=len(ids) or any(i.casefold()=='mix' for i in ids)):
        raise ValueError('声部 ID 须唯一（忽略大小写）且不能为 mix，使用字母、数字、横线或下划线')
    if not notes or len(set(note_ids)) != len(notes):
        raise ValueError('主题须含唯一编号的音符')
    last = F(0)
    for n in notes:
        n['at'], n['duration'] = rational(n['at']), rational(n['duration'])
        if n['at'] < last or n['duration'] <= 0 or not 0 < n['accent'] <= 1:
            raise ValueError('主题须单声部，无负时间、重叠、零时长或无效力度')
        last = n['at'] + n['duration']
    override = scenario.get('tempo', {})
    if set(override) - set(ids):
        raise ValueError('速度表含未知声部')
    for v in voices:
        tempo = [(rational(b), rational(r)) for b, r in override.get(v['id'], v['tempo'])]
        beats = [b for b, _ in tempo]
        if not tempo or beats[0] != 0 or beats != sorted(set(beats)) or any(r <= 0 for _, r in tempo):
            raise ValueError('速度表须从 0 开始并严格递增，秒/拍须为正数')
        if v['instrument'] not in {'wood','reed','glass'} or not -1 <= v['pan'] <= 1:
            raise ValueError('不支持的音色或声像')
        if any(not isinstance(n['midi'] + v['transpose'], int) or not 0 <= n['midi'] + v['transpose'] <= 127 for n in notes):
            raise ValueError('移调后的 MIDI 音高须为 0–127 整数')
        v['tempo'] = tempo
    ms = scenario['meetings']
    if len({m['id'] for m in ms}) != len(ms):
        raise ValueError('要求 ID 重复')
    for m in ms:
        if len(m['voices']) != 2 or len(set(m['voices'])) != 2 or set(m['voices']) - set(ids) or m['note'] not in note_ids or m['edge'] not in ('attack','release'):
            raise ValueError('无效会合，需两个不同声部、相同主题音符和 attack/release')
    if not isinstance(score['sample_rate'], int) or not 8000 <= score['sample_rate'] <= 96000:
        raise ValueError('采样率须为 8000–96000 Hz 的整数')
    return score, scenario


def elapsed(tempo, beat):
    total = F(0)
    for i, (start, seconds) in enumerate(tempo):
        end = min(beat, tempo[i+1][0]) if i+1 < len(tempo) else beat
        if end <= start:
            break
        total += (end-start) * seconds
    return total


def path_between(graph, source, target):
    queue = deque([source])
    prev = {source: None}
    while queue:
        a = queue.popleft()
        if a == target:
            path = []
            while prev[a] is not None:
                edge = prev[a]
                path.append(edge)
                a = edge[0]
            return path[::-1]
        for e in graph[a]:
            if e[1] not in prev:
                prev[e[1]] = e
                queue.append(e[1])
    return None


def solve(score, scenario):
    voices = {v['id']:v for v in score['voices']}
    notes = {n['id']:n for n in score['theme']}
    graph = {i:[] for i in voices}
    for m in scenario['meetings']:
        a,b = m['voices']
        n = notes[m['note']]
        beat = n['at'] + (n['duration'] if m['edge']=='release' else 0)
        delta = elapsed(voices[a]['tempo'], beat) - elapsed(voices[b]['tempo'], beat)
        reverse = (b,a,-delta,m['id'])
        existing = path_between(graph, a, b)
        if existing is not None:
            closed = existing + [reverse]
            total = sum(e[2] for e in closed)
            if total:
                return dict(status='conflict',cycle=[dict(source=s,target=t,delta_s=str(d),meeting=m_id) for s,t,d,m_id in closed],sum_s=str(total))
        else:
            graph[a].append((a,b,delta,m['id']))
            graph[b].append(reverse)
    entries = {}
    groups = []
    for voice in voices:
        if voice in entries:
            continue
        positions = {voice:F(0)}
        queue = deque([voice])
        while queue:
            a = queue.popleft()
            for _,b,d,_ in graph[a]:
                if b not in positions:
                    positions[b] = positions[a] + d
                    queue.append(b)
        base = min(positions.values())
        entries.update({k:v-base for k,v in positions.items()})
        groups.append(list(positions))
    return dict(status='ok',entry_s={k:str(v) for k,v in entries.items()},components=groups,
                free_relative_offsets=len(groups)-1,normalization='each component earliest entry at 0')


def sample(t, rate):
    return (2*t*rate+1)//2


def compile_events(score, solution):
    events = []
    for v in score['voices']:
        entry = F(solution['entry_s'][v['id']])
        for n in score['theme']:
            on = entry + elapsed(v['tempo'],n['at'])
            off = entry + elapsed(v['tempo'],n['at']+n['duration'])
            events.append(dict(voice=v['id'],note=n['id'],beat=str(n['at']),duration_beats=str(n['duration']),
                               midi=n['midi']+v['transpose'],on_s=str(on),off_s=str(off),
                               on_sample=sample(on,score['sample_rate']),off_sample=sample(off,score['sample_rate'])))
    return events


def write_csv(path, rows, fields=None):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_bundle(score, scenario, solution, out, table_only=False):
    out.mkdir(parents=True,exist_ok=False)
    write_json(out/'solution.json',solution)
    if solution['status'] == 'conflict':
        return
    events = compile_events(score,solution)
    write_csv(out/'events.csv',events)
    echoes = []
    for n in score['theme']:
        these = {e['voice']:F(e['on_s']) for e in events if e['note']==n['id']}
        for a,b in combinations(these,2):
            echoes.append(dict(note=n['id'],beat=str(n['at']),a=a,b=b,delta_b_minus_a_s=str(these[b]-these[a])))
    write_csv(out/'echo.csv',echoes,['note','beat','a','b','delta_b_minus_a_s'])
    if not table_only:
        from render import render
        render(score,scenario,events,out)


def publish(score, scenario, solution, out, table_only=False):
    if out.exists():
        raise FileExistsError(f'输出目录已存在：{out}')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.canon-',dir=out.parent) as temporary:
        staged = Path(temporary)/'bundle'
        write_bundle(score,scenario,solution,staged,table_only)
        if out.exists():
            raise FileExistsError(f'输出目录已存在：{out}')
        staged.rename(out)


def main():
    p = argparse.ArgumentParser(description='解速度卡农并生成可播放 WAV、秒尺和事件谱')
    p.add_argument('scenario',type=Path)
    p.add_argument('out',type=Path,help='新的输出目录')
    p.add_argument('--table-only',action='store_true',help='只求解并导出时间表')
    args = p.parse_args()
    try:
        score,scenario = read_score(args.scenario)
        solution = solve(score,scenario)
        publish(score,scenario,solution,args.out,args.table_only)
    except (ValueError, KeyError, TypeError, IndexError, ZeroDivisionError, OSError) as e:
        p.exit(2,f'输入或输出错误：{e}\n')
    print(json.dumps(solution, ensure_ascii=False))
    return 3 if solution['status']=='conflict' else 0

if __name__ == '__main__':
    sys.exit(main())
