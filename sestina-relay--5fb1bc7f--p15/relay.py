#!/usr/bin/env python3
"""Sestina Relay · 离线合写与校稿"""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from src import relay as R
from src.edition import printed, plaintext
from src.collation import FOCI, collate, html_edition, text_edition


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + '\n'


def load(path):
    def unique(pairs):
        obj = {}
        for k, val in pairs:
            R.require(k not in obj, f'JSON 重复字段 {k}')
            obj[k] = val
        return obj
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique)


def newfile(path, obj):
    target = Path(path)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent,
                                         delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(dump(obj))
        os.link(tmp, target)
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)


@contextmanager
def editing(path):
    path = Path(path).resolve()
    lock = path.with_name(path.name + '.relay-lock')
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ValueError(f'{path.name} 正被编辑。若进程已退出，移除 {lock.name} 后重试。') from None
    os.close(fd)
    tmp = None
    try:
        doc = load(path)
        yield doc
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         delete=False) as stream:
            tmp = stream.name
            stream.write(dump(doc))
        os.replace(tmp, path)
    finally:
        if tmp:
            Path(tmp).unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def state(path):
    return R.session_ok(load(path))


def report(s):
    vals, credits, conflicts = R.readout(s)
    return {'title': s['base']['title'], 'baseline': R.ident(s['base']),
            'authors': [p['author'] for p in s['packets']], 'accepted': len(vals),
            'conflicts': conflicts, 'diagnostics': R.diagnostics(vals), 'credits': credits}


def print_report(data):
    print(f'《{data["title"]}》 · ' + ' × '.join(data['authors']))
    print(f'已取 {data["accepted"]}/{len(R.FIELDS)} 格 · {len(data["conflicts"])} 格待决'
          f' · {len(data["diagnostics"])} 项形式校验问题')
    for k, item in data['conflicts'].items():
        print(f'\n[{k}]\n  底稿  {item["base"]!r}')
        for a, v in item['authors'].items():
            print(f'  {a}  {v!r}')
    for err in data['diagnostics']:
        print('  ! ' + err)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('new', help='新建底稿')
    q.add_argument('out'); q.add_argument('--title', required=True); q.add_argument('--author', required=True)
    q.add_argument('--words', nargs=6, required=True); q.add_argument('--profile', choices=R.PROFILES, default='BE-DC-FA')
    q = sub.add_parser('deal', help='分出署名稿，可经文件或邮件独立传递')
    q.add_argument('baseline'); q.add_argument('out'); q.add_argument('--author', required=True)
    q.add_argument('--parts', nargs='+', default=['all'], help='plan、I 至 VII 或 all')
    q = sub.add_parser('write', help='修改分稿的一格，空字符串表示清除此行')
    q.add_argument('packet'); q.add_argument('field'); q.add_argument('value')
    q = sub.add_parser('merge', help='归并相同底稿上的两位作者分稿')
    q.add_argument('baseline'); q.add_argument('out'); q.add_argument('packets', nargs='+')
    q = sub.add_parser('status', help='列出待决异文与形式诊断')
    q.add_argument('session'); q.add_argument('--json', action='store_true')
    q = sub.add_parser('collate', help='对校某词尾或收束式涉及的格位、原稿、两份异文与邻行')
    q.add_argument('session'); q.add_argument('focus', choices=FOCI)
    q.add_argument('--format', choices=['text', 'json', 'html'], default='text')
    q = sub.add_parser('show', help='查看一格的全部来源、当前采用文本及历史')
    q.add_argument('session'); q.add_argument('field', choices=R.FIELDS)
    q = sub.add_parser('resolve', help='指定基线、作者或编辑文本')
    q.add_argument('session'); q.add_argument('field'); q.add_argument('--editor', required=True)
    g = q.add_mutually_exclusive_group(required=True)
    g.add_argument('--base', action='store_true'); g.add_argument('--author'); g.add_argument('--text')
    q = sub.add_parser('undo', help='撤销最近一次人工裁决')
    q.add_argument('session')
    q = sub.add_parser('publish', help='校验然后生成归档、下一轮底稿、全文与阅读印本')
    q.add_argument('session'); q.add_argument('directory')
    return p


def main():
    a = parser().parse_args()
    if a.cmd == 'new':
        newfile(a.out, R.baseline(a.title, a.words, a.profile, a.author))
    elif a.cmd == 'deal':
        newfile(a.out, R.deal(load(a.baseline), a.author, a.parts))
    elif a.cmd == 'write':
        with editing(a.packet) as packet:
            R.header(packet, 'packet')
            R.require(a.field in R.FIELDS and a.field in packet.get('entries', {}), '该格不在此分稿中')
            R.field_ok(a.field, a.value)
            packet['entries'][a.field] = a.value
    elif a.cmd == 'merge':
        s = R.merge(load(a.baseline), [load(f) for f in a.packets])
        newfile(a.out, s)
        print_report(report(s))
    elif a.cmd == 'status':
        data = report(state(a.session))
        if a.json:
            sys.stdout.write(dump(data))
        else:
            print_report(data)
    elif a.cmd == 'collate':
        data = collate(state(a.session), a.focus)
        sys.stdout.write({'text':text_edition, 'json':dump, 'html':html_edition}[a.format](data))
    elif a.cmd == 'show':
        s = state(a.session)
        k = a.field
        vals, credits, blocks = R.readout(s)
        print(dump({'field': k, 'base': s['base']['fields'][k],
                    'submissions': {p['author']: p['entries'][k] for p in s['packets'] if k in p['entries']},
                    'pending': k in blocks, 'accepted': vals.get(k), 'credits': credits.get(k),
                    'active_decisions': [e for e in s['history'] if e['field'] == k],
                    'withdrawn_decisions': [e for e in s.get('withdrawn', []) if e['field'] == k]}), end='')
    elif a.cmd in ('resolve', 'undo'):
        with editing(a.session) as s:
            R.session_ok(s)
            if a.cmd == 'undo':
                R.require(s['history'], '没有可撤销的人工裁决')
                e = s['history'].pop()
                s.setdefault('withdrawn', []).append(e)
                print(f'已撤销 {e["field"]}。原裁决可由 show 查看。')
            else:
                mode = 'base' if a.base else 'author' if a.author is not None else 'edit'
                R.decide(s, a.field, a.editor, mode, a.author if mode == 'author' else a.text)
                print(f'{a.field} 已取。')
    else:
        s = state(a.session)
        b = R.finalize(s)
        target = Path(a.directory)
        R.require(not target.exists(), f'为保留已有归档，请选择新目录：{target}')
        with tempfile.TemporaryDirectory(dir=target.parent) as staging:
            folder = Path(staging) / 'edition'
            folder.mkdir()
            newfile(folder / 'session.json', s)
            newfile(folder / 'baseline.json', b)
            newfile(folder / 'report.json', report(s))
            (folder / 'manuscript.txt').write_text(plaintext(b), encoding='utf-8')
            (folder / 'reading.html').write_text(printed(b), encoding='utf-8')
            folder.rename(target)
        print(f'已定稿 39 行 → {target}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        print(f'错误：{error}', file=sys.stderr)
        sys.exit(2)
