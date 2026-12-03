"""Build this batch's Markdown gallery from its 16 saved project records."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SECTIONS = [
    ('可直接体验的作品与纸样', ['P09', 'P11', 'P14', 'P12']),
    ('文件检查与工作流', ['P05', 'P06', 'P07', 'P08', 'P10']),
    ('可重做的实验', ['P01', 'P02', 'P03', 'P04']),
    ('编译、枚举与逐拍执行', ['P13', 'P15', 'P16']),
]
PREVIEWS = {'P09': 'demo/desktop.jpg', 'P11': 'evidence/folio-proof.jpg',
            'P14': 'evidence/desktop-v3.png', 'P12': 'evidence/numpad.png',
            'P06': 'evidence/compiler-plate.png'}
def build():
    choices = json.loads((HERE / 'candidates.json').read_text())['selected']
    by_slot = {p['slot']: p['project_path'] for p in choices}
    lines = ['# 20261202-427db095 · 作品与实验', '',
             '水拓环衬可在浏览器中换色、梳划和重印。折染作品册和键盘定位板可直接打开 PDF。各项目下方的命令在对应源码目录执行。', '',
             '[批次报告](report.md) · [代码与评审版本](versions.md) · [全仓作品索引](../../catalog/README.md)', '']
    for heading, slots in SECTIONS:
        lines.extend(['## ' + heading, ''])
        for slot in slots:
            folder = by_slot[slot]
            meta = json.loads((ROOT / folder / 'project.json').read_text())
            path = '../../../' + folder + '/'
            lines.extend([f"### {slot}　{meta['title']}", '',
                          meta['core_mechanism'].rstrip('。.') + '。', '',
                          f"{meta['status']} · {meta['version']}", '',
                          f"[运行说明]({path}README.md) · [演示]({path}{meta['demo']}) · [独立审查]({path}{meta['review']})", '',
                          '```sh', meta['run'], '```', ''])
            if slot in PREVIEWS:
                lines.extend([f"![{meta['title']}]({path}{PREVIEWS[slot]})", ''])
    (HERE / 'gallery.md').write_text('\n'.join(lines))
if __name__ == '__main__':
    build()
