"""Build the batch reading and running guide from project records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CATEGORIES = {'F': '探索研发', 'C': '实用独立软件', 'G': '基础系统', 'B': '游戏', 'A': '视觉与交互作品'}

def link(folder, label, target):
    if not isinstance(target, str) or not (folder / target).is_file():
        return '待收录'
    return f'[{label}](../../../{folder.name}/{target})'

def main():
    lines = ['# 十六项作品的体验与复现', '',
             '喜欢从作品入手，可以先读 P14 的双人分角谱，或下载 P15 的纸样。想试一个可核验的决策，可以在 P12 看第二步消元怎样决定整张图的最小宽度。要在厨房或车间试用，从 P06 和 P08 的演练工单开始。', '',
             '下表中的命令在相应项目目录内运行。静态页面通过命令列出的本地端口打开，P11 由随附的 Python 服务计算。直接阅读成果时，图像、PDF、JSON 和 CLI 实录均可在仓库中打开。', '']
    rows = []
    for file in sorted((HERE/'briefs').glob('P??.json')):
        brief = json.loads(file.read_text())
        folder = ROOT/brief['directory']
        path = folder/'project.json'
        data = json.loads(path.read_text()) if path.is_file() else {}
        rows.append((brief, folder, data))
    for category, heading in CATEGORIES.items():
        lines.extend(['## '+heading, '', '| 项目与用途 | 运行方法 | 实际产物 | 版本与审查 |',
                      '|---|---|---|---|'])
        for brief, folder, data in rows:
            if brief['category'][0] != category:
                continue
            title = link(folder,brief['slot']+' '+brief['title'],'README.md')
            demo = link(folder,'打开展示',data.get('demo'))
            if (folder/'index.html').is_file():
                demo += ' · '+link(folder,'本地页面','index.html')
            review = link(folder,'独立审查',data.get('review'))
            run = str(data.get('run','见项目说明')).replace('|','&#124;')
            lines.append(f"| {title}　{brief['purpose']} | `{run}` | {demo} | {data.get('version','')} · {data.get('status','在研')} · {review} |")
        lines.append('')
    lines.extend(['## 复查来源与证据', '',
                  '每个项目说明均通往其源代码、样例、实验记录及适用范围。立项时查到的需求、研究先例、差异和三个参照按槽位存放在 [项目选题档案](briefs/) 中。执行环境、远端保存和仍待实物核验的项目见 [批次报告](report.md)。',''])
    (HERE/'gallery.md').write_text('\n'.join(lines))

if __name__ == '__main__':
    main()
