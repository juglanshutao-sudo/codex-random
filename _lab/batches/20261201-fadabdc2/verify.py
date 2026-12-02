"""Validate cross-references in this batch, then build its compact showcase."""
from pathlib import Path
import json, re, sys
from urllib.parse import quote
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BATCH = HERE.name
CATEGORIES = {'A':'生成艺术','B':'游戏','C':'实用软件','D':'创作工具','E':'AI 工作流','F':'科研','G':'基础系统'}

def owned_file(folder, rel):
    path = (folder / rel).resolve()
    if not path.is_relative_to(folder.resolve()) or not path.is_file():
        raise ValueError(f'{folder.name}: missing or out-of-scope file: {rel}')
    return path

def collect():
    records = {}
    for path in ROOT.glob('*/project.json'):
        data = json.loads(path.read_text())
        if data.get('batch_id') != BATCH:
            continue
        slot = data['slot']
        if slot in records or data['project_id'] != f'{BATCH}-{slot}' or path.parent.name != data['path']:
            raise ValueError(f'duplicate or inconsistent identity at {path}')
        records[slot] = data
    if sorted(records) != [f'P{i:02d}' for i in range(1,17)]:
        raise ValueError('missing canonical records for this batch')
    return records

def verify(records):
    if sum(r['research'] for r in records.values()) < 4 or sum(r['demand_driven'] for r in records.values()) < 4:
        raise ValueError('batch quotas incomplete')
    if len({r['owner'] for r in records.values()}) != len(records):
        raise ValueError('project leads must be distinct')
    receipts = json.loads((HERE/'acceptance/summary.json').read_text())
    if len(receipts) != len(records) or {r['slot'] for r in receipts} != set(records):
        raise ValueError('incomplete batch replay')
    for receipt in receipts:
        slot = receipt['slot']
        log = (HERE/'acceptance'/f'{slot}.txt').read_text()
        if (receipt['source_commit'] != records[slot]['code_commit'] or receipt['exit'] != 0 or
                log.count('\nexit 0\n') != receipt['commands'] or receipt['source_commit'] not in log):
            raise ValueError(f'{slot}: acceptance receipt mismatch')
    for slot, data in records.items():
        folder = ROOT / data['path']
        if data['category'] not in CATEGORIES:
            raise ValueError(f'{slot}: unknown category')
        for key in ('demo','review','evidence','stages'):
            owned_file(folder,data[key])
        owned_file(folder,'README.md')
        if data['status'] != '已完成' or not re.fullmatch('[a-f0-9]{40}', data['code_commit']):
            raise ValueError(f'{slot}: missing accepted code version')
        reviewers = [r['reviewer'] for r in data['reviews']]
        if len(reviewers) != len(set(reviewers)) or data['owner'] in reviewers:
            raise ValueError(f'{slot}: reviewer identity conflict')
        minimum = 3 if data['research'] else 1
        if len(reviewers) < minimum:
            raise ValueError(f'{slot}: missing independent reviewers')
        for review in data['reviews']:
            final = owned_file(folder, review['record']).read_text()
            owned_file(folder, review['initial_record'])
            if review['source_commit'] not in final and review['source_commit'][:12] not in final:
                raise ValueError(f'{slot}: report does not name reviewed code')
            if not re.fullmatch('[0-9a-f]{40}',review['source_commit']):
                raise ValueError(f'{slot}: unpinned review')
        if not data['run'] or not data['verify_command']:
            raise ValueError(f'{slot}: missing runnable command')

def render(records):
    lines = ['# 20261201-fadabdc2 · 作品与复现入口','',
             '每项均有独立目录。点击项目名查看运行说明，点击产物查看实物或实验结果。','',
             '| 作品与运行说明 | 类别 | 可以做什么 | 产物与验证 |','|---|---|---|---|']
    for slot,data in sorted(records.items()):
        prefix='../../../'+quote(data['path'])+'/'
        links=' · '.join(f'[{label}]({prefix}{quote(data[key])})' for label,key in [('产物','demo'),('证据','evidence'),('独立审查','review')])
        lines.append(f"| [{slot} · {data['title']}]({prefix}) | {CATEGORIES[data['category']]} | {data['main_user_action']} | {links} |")
    lines.extend(['','[批次报告](report.md) · [候选与共同登记](discovery.md)',''])
    return '\n'.join(lines)

def main():
    records=collect()
    verify(records)
    text=render(records)
    path=HERE/'README.md'
    if sys.argv[1:]==['--write']:
        path.write_text(text)
    elif sys.argv[1:]:
        raise SystemExit('usage: python verify.py [--write]')
    elif not path.is_file() or path.read_text()!=text:
        raise SystemExit('showcase needs regeneration with --write')
    print(f'Verified {len(records)} project records and {sum(len(r["reviews"]) for r in records.values())} independent review entries.')

if __name__=='__main__':
    main()
