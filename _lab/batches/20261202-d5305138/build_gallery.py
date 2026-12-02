"""Build the batch reading room from current metadata and actual review files."""
import json
from pathlib import Path

BATCH = Path(__file__).resolve().parent
ROOT = BATCH.parents[2]
PREVIEWS = {
    'P01': 'evidence/study/map.png',
    'P02': 'evidence/study/errors.png',
    'P03': 'evidence/composition/convergence.png',
    'P04': 'evidence/escape/radial.png',
    'P07': 'evidence/preview-384-detail.png',
    'P08': 'v3/demo/edited/adaptive.png',
    'P09': 'evidence/v3/workflow/reduction-preview.png',
    'P10': 'evidence/v3/loop-conflict.png',
    'P11': 'evidence/demo/boundaries.png',
    'P12': 'artifacts/v3/closed.preview.png',
    'P13': 'evidence/v3/cooperation-preview.png',
    'P14': 'outputs/v3/performance/contact-sheet.png',
    'P15': 'evidence/v3/run/custom/media/poster.png',
    'P16': 'outputs/v3/conservative-print-preview.png',
}


def display(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def reports(directory, slot):
    if int(slot[1:]) <= 4:
        paths = [f'docs/reviews/research-{role}-v3.json' for role in 'abc']
    else:
        role = 'ops' if int(slot[1:]) <= 8 else 'systems' if int(slot[1:]) <= 12 else 'creative'
        paths = [f'docs/reviews/{role}-v3.json']
    result = []
    for path in paths:
        file = directory / path
        if file.is_file():
            result.append((path, json.loads(file.read_text())))
    return paths, result


def main():
    rows = json.loads((BATCH / 'selected.json').read_text())
    projects = []
    for row in rows:
        directory = ROOT / row['path']
        data = json.loads((directory / 'project.json').read_text())
        expected, actual = reports(directory, row['slot'])
        passed = len(actual) == len(expected) and all(r.get('verdict') == 'pass' for _, r in actual)
        projects.append((row, data, actual, passed))
    passed_count = sum(passed for _, _, _, passed in projects)
    state = json.loads((BATCH / 'state.json').read_text())
    delivered = state.get('completed_projects', 0)
    lines = ['# 自主研发实验室 · 20261202-d5305138', '',
             '## 从这里开始', '',
             f'本批有 **16 个独立项目**，由 16 位不同负责人完成。当前固定领域终审通过 **{passed_count}/16**；'
             f'完成远端交付并记录回读的项目为 **{delivered}/16**。研究项目各有 A、B、C 三份独立评审。', '',
             '下方图像均为实际运行、计算或渲染所得。源码、输入、失败案例、原始结果和评审脚本可从每项入口继续查看。'
             '原始 README 或历史报告中的阶段状态保留当时事实；当前状态以项目元数据、最终评审和批次交付回执为准。', '',
             '[完整交付说明](release-notes.md) · [原人最终发布审计](release-audit/FINAL-9C3BD8.md) · '
             '[交付闭环终核](release-audit/CLOSURE-1DB992.md) · '
             '[成果载荷回读](delivery/main-payload-readback.json) · [16/16交付状态回读](delivery/bookkeeping-readback.json) · '
             '[记账独立复核](release-audit/BOOKKEEPING-4342.md) · [完成登记回读](delivery/coordination-complete-readback.json) · '
             '[首次认领回执](coordination-receipt.json) · [阶段与验证记录](state.json) · [原始批次计划](plan.md)', '',
             '| 槽位 | 项目 / 版本 | 核心机制 | 最终领域评审 |', '|---|---|---|---|']
    details = []
    for row, data, actual, passed in projects:
        slot = row['slot']
        directory = ROOT / row['path']
        url = '../../../' + row['path'] + '/'
        mechanism = display(data.get('current_mechanism', data.get('core_mechanism', row['core_mechanism'])))
        title = row['title']
        version = data.get('version', '见项目元数据')
        verdict = '通过；等待交付回执' if passed and delivered < 16 else '通过' if passed else '进行中'
        lines.append(f'| {slot} | [{title}]({url}README.md) / {version} | {mechanism.replace(chr(10), " ").replace("|", "/")} | {verdict} |')
        details += [f'## {slot} · {title}', '', mechanism, '', f'版本：**{version}** · 类别：**{row["category"]}** · 领域终审：**{verdict}**。', '']
        preview = PREVIEWS.get(slot)
        if preview:
            assert (directory / preview).is_file(), (slot, preview)
            details += [f'![{title} 的实际输出]({url}{preview})', '']
        run = data.get('run')
        if run:
            details += ['先按项目 README 安装依赖，再在对应项目目录执行：', '', '```sh',
                        f'cd {row["path"]}', display(run), '```', '']
        links = [f'[说明与安装]({url}README.md)', f'[项目当前事实]({url}project.json)',
                 f'[迭代记录]({url}docs/iterations.md)', f'[负责人报告]({url}docs/owner-report.md)']
        demo = data.get('demo')
        if isinstance(demo, str) and demo:
            assert (directory / demo).exists(), (slot, demo)
            links.append(f'[实际演示 / 成果]({url}{demo})')
        details += [' · '.join(links), '']
        for path, report in actual:
            md = path[:-5] + '.md'
            target = md if (directory / md).exists() else path
            reviewer = report.get('reviewer', '见报告')
            if isinstance(reviewer, dict):
                reviewer = reviewer.get('identity', '见报告')
            details += [f'- [独立评审 {reviewer}]({url}{target})：`{report.get("verdict", "pending")}`；'
                        f'[机器可读报告]({url}{path})。']
        if actual:
            details.append('')
        negatives = data.get('negative_results', [])
        if negatives:
            details += ['### 结果边界与保留的负结果', '']
            if isinstance(negatives, list):
                details += ['- ' + display(item) for item in negatives]
            else:
                details.append(display(negatives))
            details.append('')
    (BATCH / 'gallery.md').write_text('\n'.join(lines + [''] + details).rstrip() + '\n')
    print(json.dumps({'projects': len(projects), 'final_review_passes': passed_count, 'delivered': delivered,
                      'previews_verified_present': len(PREVIEWS)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
