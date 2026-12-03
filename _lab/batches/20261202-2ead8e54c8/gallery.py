"""Build this batch's reading guide from the committed briefs and project records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def link(folder, label, target):
    if not isinstance(target, str) or not (folder / target).is_file():
        return '待收录'
    return f'[{label}](../../../{folder.name}/{target})'


def main():
    lines = ['# 十六项作品的体验与复现', '',
             '从项目说明进入操作或实验。图像、印刷件、CLI 输出和审查结论均链接到对应项目目录。', '',
             '| 槽位 | 作品与类别 | 当前状态 | 操作与产物 | 独立审查 |',
             '|---|---|---|---|---|']
    notes = []
    for file in sorted((HERE/'briefs').glob('P??.json')):
        brief = json.loads(file.read_text())
        folder = ROOT/brief['directory']
        path = folder/'project.json'
        data = json.loads(path.read_text()) if path.exists() else {}
        title = brief['title']
        readme = link(folder, title, 'README.md') if (folder/'README.md').is_file() else title
        demo = link(folder, '演示或实验结果', data.get('demo'))
        review = link(folder, '审查与复验', data.get('review'))
        lines.append(f"| {brief['slot']} | {readme} · {brief['category'][0]} | {data.get('status','在研')} | {demo} | {review} |")
        notes.append(f"- **{brief['slot']} {title}**　{brief['purpose']}")
    lines += ['', '## 按用途选择', '', *notes, '', '[批次记录](report.md)', '']
    (HERE/'gallery.md').write_text('\n'.join(lines))


if __name__ == '__main__':
    main()
