"""Derive a truthful batch gallery from canonical per-project metadata."""
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]


def main():
    rows = json.loads((BATCH / 'selected.json').read_text())
    lines = ['# 自主研发实验室 · 20261202-d5305138', '',
             '16 个独立项目，六类载体。项目事实以各目录的 project.json、源码和独立评审为准；登记、实现、审查、远端保存分别记录。', '',
             '[批次说明](plan.md) · [登记回执](coordination-receipt.json) · [原始任务约定](briefs/COMMON.md)', '',
             '| 槽位 | 作品 / 类别 | 独特机制 | 当前事实 |', '|---|---|---|---|']
    details = []
    for row in rows:
        directory = ROOT / row['path']
        meta = directory / 'project.json'
        data = json.loads(meta.read_text()) if meta.exists() else {}
        url = '../../../' + row['path'] + '/'
        status = data.get('status', '已登记，尚未交付')
        lines.append(f'| {row["slot"]} | [{row["title"]}]({url}) / {row["category"]} | {row["core_mechanism"]} | {status} |')
        details += [f'## {row["slot"]} · {row["title"]}', '', row['core_mechanism'], '', f'状态：**{status}**。', '']
        if data.get('run'):
            details += [f'运行：在 `{row["path"]}` 目录执行：', '', '```sh', str(data['run']), '```', '']
        details.append(f'[源码与说明]({url}README.md) · [项目事实]({url}project.json)')
        for field, label in [('review', '独立审查'), ('demo', '演示 / 实际输出')]:
            if isinstance(data.get(field), str) and data[field]:
                details.append(f'[{label}]({url}{data[field]})')
        details.append('')
    (BATCH / 'gallery.md').write_text('\n'.join(lines + [''] + details).rstrip() + '\n')
    print(f'Generated gallery for {len(rows)} slots; statuses taken from actual metadata')


if __name__ == '__main__':
    main()
