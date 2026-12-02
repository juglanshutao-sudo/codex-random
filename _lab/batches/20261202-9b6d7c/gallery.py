"""Render this batch's index from its project records. Run from any directory."""
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def display(text):
    return ' '.join(str(text).replace('|', '／').split())


def link(label, directory, relative):
    location = Path(relative)
    if location.is_absolute() or '..' in location.parts:
        raise ValueError(f'Expected project-relative link: {relative}')
    target = directory / location
    if not target.exists():
        raise ValueError(f'Missing linked artifact: {target}')
    return f'[{label}](../../../{quote(target.relative_to(ROOT).as_posix())})'


def main():
    lines = ['# 第 9b6d7c 批作品与实验', '',
             '每个项目提供独立运行入口。研究项目附原始数据和复现条件；艺术作品可直接打开对应的演示文件。',
             '', '| 项目 | 类别 | 体验与核心机制 | 状态 | 入口 |',
             '|---|---|---|---|---|']
    for brief in sorted((HERE / 'briefs').glob('P??.json')):
        spec = json.loads(brief.read_text())
        directory = ROOT / spec['project_path']
        record = directory / 'project.json'
        if not record.exists():
            lines.append(f"| {spec['slot']} {display(spec['title'])} | {spec['category']} | {display(spec['goal'])} | 在研 | [立项](briefs/{brief.name}) |")
            continue
        item = json.loads(record.read_text())
        if item['project_id'] != spec['project_id']:
            raise ValueError(f"Project identity mismatch: {record}")
        links = [link('运行与源码', directory, 'README.md')]
        for field, label in [('demo','体验'), ('review','评审')]:
            if item.get(field):
                links.append(link(label, directory, item[field]))
        lines.append(f"| {spec['slot']} {display(item['title'])} | {item['category']} | {display(item['core_mechanism'])} | {display(item['status'])} | {' · '.join(links)} |")
    lines.extend(['', '[选题及并发避重记录](selection.json) · [启动基线](START.md)', ''])
    (HERE / 'README.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    main()
