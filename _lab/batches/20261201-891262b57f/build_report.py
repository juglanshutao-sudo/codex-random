"""Render this batch's Markdown report from its sixteen source records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREFIX = '../../../'


def local(p, name, label):
    return f'[{label}]({PREFIX}{p}/{name})'


def render():
    projects = sorted((json.loads(p.read_text()) for p in ROOT.glob('*--891262b57f--p*/project.json')), key=lambda x: x['slot'])
    assert [p['slot'] for p in projects] == [f'P{i:02}' for i in range(1, 17)]
    assert len({p['project_id'] for p in projects}) == 16
    headings = ['# 批次作品与证据', '', '[批次背景、登记与环境](README.md) · [共享作品索引](../../catalog/README.md)', '',
                '| 槽位 | 作品与类别 | 用途和操作 | 实际验证结果 | 研发状态 | 证据与评审 |',
                '| --- | --- | --- | --- | --- | --- |']
    for p in projects:
        folder = p['path']
        links = []
        for key, label in [('demo','示例'),('evidence','证据'),('review','评审')]:
            if p.get(key):
                assert (ROOT / folder / p[key]).exists(), (folder, key)
                links.append(local(folder, p[key], label))
        title = local(folder, '', p['title'])
        headings.append(f"| {p['slot']} | {title} · {p['category']} | {p['purpose']} | {p.get('outcome','待验证')} | {p['status']} | {' · '.join(links) or '待记录'} |")
    previews = [(p, p.get('screenshot')) for p in projects if p.get('screenshot')]
    if previews:
        headings.extend(['', '## 实际运行画面', ''])
        for item, screenshot in previews:
            assert (ROOT / item['path'] / screenshot).is_file()
            target = PREFIX + item['path'] + '/'
            headings.extend([f"**{item['slot']}　{item['title']}**", '', f'<a href="{target}"><img src="{target}{screenshot}" width="580" alt="{item["title"]}实际操作画面"></a>', ''])
    return '\n'.join(headings).rstrip() + '\n'


if __name__ == '__main__':
    (HERE/'report.md').write_text(render())
