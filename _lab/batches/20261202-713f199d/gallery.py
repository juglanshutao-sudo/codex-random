"""Generate this batch's gallery using the registered paths and project metadata."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = dict(A='视觉与交互', B='游戏', C='实用软件', D='创作工具', F='工程与科研', G='基础系统')

def render():
    items = []
    for brief in sorted((HERE / 'briefs').glob('P??.json')):
        claim = json.loads(brief.read_text())
        directory = ROOT / claim['project_path']
        data = json.loads((directory / 'project.json').read_text())
        if data.get('project_id') != claim['project_id']:
            raise ValueError(f'项目身份不符 {directory}')
        items.append((claim, data, directory))
    if len(items) != 16:
        raise ValueError('预期 16 个不同槽位')
    lines = ['# 作品、实验与运行入口', '', '每项的运行命令从项目自己的目录执行。图版、实验数据、可玩的界面和独立评审随对应源码保存。', '']
    for category, title in CATEGORIES.items():
        group = [(r, d, p) for r, d, p in items if r['category'] == category]
        if not group:
            continue
        lines.extend([f'## {title}', ''])
        for claim, data, directory in group:
            link = '../../../' + claim['project_path'] + '/'
            slot = claim['slot']
            lines.extend([f"### {slot} · [{claim['name']}]({link})", '', claim['core_mechanism'], '',
                          f"当前状态：{data.get('status', '已登记')}。", ''])
            if isinstance(data.get('run'), str):
                lines.extend(['```sh',data['run'],'```', ''])
            anchors = []
            for key, label in [('demo', '体验与演示'),('review', '独立审查')]:
                value = data.get(key)
                if isinstance(value, str) and (directory / value).exists():
                    anchors.append(f'[{label}]({link}{value})')
            if (HERE/'reviews'/slot).is_dir():
                anchors.append(f'[评审原始依据](reviews/{slot}/)')
            if anchors:
                lines.extend([' · '.join(anchors), ''])
    return '\n'.join(lines)

if __name__ == '__main__':
    (HERE/'gallery.md').write_text(render(),encoding='utf8')
