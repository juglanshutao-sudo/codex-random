"""Rebuild this batch's Markdown gallery from the sixteen project records."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def render():
    records = json.loads((HERE / 'scope.json').read_text())
    text = [
        '# 自主研发实验室 · 20261202-d79ca99cb0', '',
        '各入口按槽位和用途排列。能直接运行的命令均从相应项目目录执行。',
        '', '[选题与查重](discovery.md) · [登记事务](https://github.com/juglanshutao-sudo/codex-random/commit/d0028e907100e97f7d1fdf8cae7a4accfa9d091e) · [全仓分类索引](../../catalog/README.md)',
        '', '| 项目 | 类别与机制 | 实际状态 | 体验、运行与审查 |',
        '|---|---|---|---|',
    ]
    for item in records:
        directory = item['project_path']
        meta = json.loads((ROOT / directory / 'project.json').read_text())
        assert item['project_id'] == meta['project_id']
        prefix = '../../../' + directory + '/'
        links = []
        for field, title in [('demo', '演示'), ('review', '审查')]:
            if meta.get(field):
                link = ROOT / directory / meta[field]
                if not link.exists():
                    raise ValueError(f'{directory}: missing {meta[field]}')
                links.append(f'[{title}]({prefix}{meta[field]})')
        if meta.get('run'):
            links.append(f"`{meta['run']}`")
        text.append(f"| [{item['slot']} · {meta['title']}]({prefix}) | {meta['category']} · {meta['core_mechanism']} | {meta['status']} | {' · '.join(links)} |")
    return '\n'.join(text) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    content = render()
    output = HERE / 'README.md'
    if args.check:
        if output.read_text() != content:
            raise SystemExit('Batch gallery needs rebuilding')
    else:
        output.write_text(content)
